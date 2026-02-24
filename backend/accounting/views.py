import logging
from datetime import date, datetime

from django.contrib.auth import authenticate
from django.core.management import call_command
from django.db import connections, connection
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from accounting.models import (
    AccountType,
    Branch,
    ChartOfAccounts,
    Company,
    CompanyDatabaseRoute,
    FiscalYear,
    Journal,
    JournalEntry,
    JournalEntryLine,
    Party,
    User,
)
from accounting.serializers import (
    AccountTypeSerializer,
    BranchSerializer,
    ChartOfAccountsSerializer,
    ChartOfAccountsTreeSerializer,
    CompanySerializer,
    CreateCompanySerializer,
    FiscalYearSerializer,
    JournalEntryListSerializer,
    JournalEntrySerializer,
    JournalSerializer,
    LoginSerializer,
    PartySerializer,
    UserSerializer,
    VerifyCompanySerializer,
)
from accounting.services import JournalEntryService, ReportService
from accounting.thread_local import get_current_db_alias, set_current_db_alias

logger = logging.getLogger(__name__)


# =============================================================================
# Auth Views
# =============================================================================

@api_view(['POST'])
@permission_classes([AllowAny])
def verify_company(request):
    """Step 1: Verify that a company code exists."""
    serializer = VerifyCompanySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    company_code = serializer.validated_data['company_code']
    exists = CompanyDatabaseRoute.objects.using('routes').filter(
        company_code=company_code
    ).exists()

    if exists:
        return Response({'valid': True, 'company_code': company_code})
    return Response(
        {'valid': False, 'error': 'Company not found'},
        status=status.HTTP_404_NOT_FOUND,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Step 2: Authenticate with company context, return JWT."""
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    company_code = serializer.validated_data['company_code']
    username = serializer.validated_data['username']
    password = serializer.validated_data['password']

    # Look up company database
    try:
        route = CompanyDatabaseRoute.objects.using('routes').get(company_code=company_code)
    except CompanyDatabaseRoute.DoesNotExist:
        return Response(
            {'error': 'Company not found'},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Set up the company database connection
    db_alias = f'company_{company_code}'
    if db_alias not in connections.databases:
        connections.databases[db_alias] = {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': route.db_name,
            'USER': route.db_user,
            'PASSWORD': route.db_password,
            'HOST': route.db_host,
            'PORT': route.db_port,
            'ATOMIC_REQUESTS': False,
            'AUTOCOMMIT': True,
            'CONN_MAX_AGE': 600,
            'CONN_HEALTH_CHECKS': False,
            'OPTIONS': {},
            'TIME_ZONE': None,
        }

    set_current_db_alias(db_alias)

    # Find user in company database
    try:
        user = User.objects.using(db_alias).get(username=username)
    except User.DoesNotExist:
        return Response(
            {'error': 'Invalid credentials'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.check_password(password):
        return Response(
            {'error': 'Invalid credentials'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_active:
        return Response(
            {'error': 'Account is disabled'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    refresh['company_code'] = company_code
    refresh['username'] = username

    company = Company.objects.using(db_alias).first()

    return Response({
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
        },
        'company': {
            'code': company_code,
            'name': company.name if company else company_code,
        },
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    """Logout — client should discard tokens."""
    return Response({'message': 'Logged out successfully'})


@api_view(['POST'])
@permission_classes([AllowAny])
def create_company(request):
    """Create a new company: database route + DB + migrations + seed + admin user."""
    serializer = CreateCompanySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data
    company_code = data['company_code']

    # Check if company already exists
    if CompanyDatabaseRoute.objects.using('routes').filter(company_code=company_code).exists():
        return Response(
            {'error': f'Company {company_code} already exists'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    db_name = f'company_{company_code}'
    from django.conf import settings
    db_user = settings.DB_USER
    db_password = settings.DB_PASSWORD
    db_host = settings.DB_HOST
    db_port = settings.DB_PORT

    try:
        # 1. Create the database
        default_conn = connections['default']
        default_conn.ensure_connection()
        with default_conn.connection.cursor() as cursor:
            default_conn.connection.autocommit = True
            cursor.execute(f'CREATE DATABASE "{db_name}"')

        # 2. Create route record
        CompanyDatabaseRoute.objects.using('routes').create(
            company_code=company_code,
            db_name=db_name,
            db_user=db_user,
            db_password=db_password,
            db_host=db_host,
            db_port=db_port,
        )

        # 3. Register the new database connection
        db_alias = f'company_{company_code}'
        connections.databases[db_alias] = {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': db_name,
            'USER': db_user,
            'PASSWORD': db_password,
            'HOST': db_host,
            'PORT': db_port,
            'ATOMIC_REQUESTS': False,
            'AUTOCOMMIT': True,
            'CONN_MAX_AGE': 600,
            'CONN_HEALTH_CHECKS': False,
            'OPTIONS': {},
            'TIME_ZONE': None,
        }

        # 4. Run migrations on the new database
        call_command('migrate', database=db_alias, verbosity=0)

        # 5. Create company record
        set_current_db_alias(db_alias)
        company = Company(name=data['company_name'], code=company_code,
                          gst_number=data.get('gst_number', ''),
                          address=data.get('address', ''),
                          phone=data.get('phone', ''),
                          email=data.get('admin_email', ''))
        company.save(using=db_alias)

        # 6. Create admin user
        admin_user = User(
            username=data['admin_username'],
            email=data.get('admin_email', ''),
            company=company,
            company_code=company_code,
            is_staff=True,
            is_superuser=True,
        )
        admin_user.set_password(data['admin_password'])
        admin_user.save(using=db_alias)

        # 7. Seed chart of accounts
        call_command(
            'seed_chart_of_accounts',
            f'--company-code={company_code}',
            f'--database={db_alias}',
            verbosity=0,
        )

        return Response({
            'message': f'Company {company_code} created successfully',
            'company': {
                'code': company_code,
                'name': data['company_name'],
            },
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        logger.error(f"Failed to create company {company_code}: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


# =============================================================================
# Foundation ViewSets
# =============================================================================

class BaseCompanyViewSet(viewsets.ModelViewSet):
    """Base ViewSet that filters queryset by current company database."""

    def get_queryset(self):
        db = get_current_db_alias()
        return self.queryset.using(db)

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()


class CompanyViewSet(BaseCompanyViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    search_fields = ['name', 'code']


class BranchViewSet(BaseCompanyViewSet):
    queryset = Branch.objects.all()
    serializer_class = BranchSerializer
    filterset_fields = ['company', 'is_active']
    search_fields = ['name', 'location']


class UserViewSet(BaseCompanyViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    filterset_fields = ['company', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']


class PartyViewSet(BaseCompanyViewSet):
    queryset = Party.objects.all()
    serializer_class = PartySerializer
    filterset_fields = ['company', 'party_type', 'is_active']
    search_fields = ['name', 'gst_number', 'phone']


# =============================================================================
# Accounting ViewSets
# =============================================================================

class FiscalYearViewSet(BaseCompanyViewSet):
    queryset = FiscalYear.objects.all()
    serializer_class = FiscalYearSerializer
    filterset_fields = ['company', 'is_closed']

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        db = get_current_db_alias()
        fy = FiscalYear.objects.using(db).get(pk=pk)
        if fy.is_closed:
            return Response(
                {'error': 'Fiscal year is already closed'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        fy.is_closed = True
        fy.save(using=db)
        return Response(FiscalYearSerializer(fy).data)


class AccountTypeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AccountType.objects.all()
    serializer_class = AccountTypeSerializer
    pagination_class = None

    def get_queryset(self):
        db = get_current_db_alias()
        return self.queryset.using(db)


class ChartOfAccountsViewSet(BaseCompanyViewSet):
    queryset = ChartOfAccounts.objects.select_related('account_type', 'parent').all()
    serializer_class = ChartOfAccountsSerializer
    filterset_fields = ['company', 'account_type', 'is_active', 'is_system', 'parent']
    search_fields = ['code', 'name']

    @action(detail=False, methods=['get'])
    def tree(self, request):
        """Return chart of accounts as a hierarchical tree."""
        db = get_current_db_alias()
        company_id = request.query_params.get('company')

        root_accounts = (
            ChartOfAccounts.objects.using(db)
            .filter(parent__isnull=True, is_active=True)
            .select_related('account_type')
        )
        if company_id:
            root_accounts = root_accounts.filter(company_id=company_id)

        serializer = ChartOfAccountsTreeSerializer(root_accounts, many=True)
        return Response(serializer.data)


class JournalViewSet(BaseCompanyViewSet):
    queryset = Journal.objects.all()
    serializer_class = JournalSerializer
    filterset_fields = ['company', 'journal_type', 'is_active']
    search_fields = ['code', 'name']


class JournalEntryViewSet(BaseCompanyViewSet):
    queryset = JournalEntry.objects.select_related(
        'journal', 'fiscal_year', 'user', 'company', 'branch'
    ).prefetch_related('lines', 'lines__account', 'lines__partner').all()
    filterset_fields = ['company', 'status', 'journal', 'entry_type', 'fiscal_year']
    search_fields = ['entry_number', 'narration', 'source_voucher_no']
    ordering_fields = ['date', 'entry_number', 'created_at', 'total_debit']

    def get_serializer_class(self):
        if self.action == 'list':
            return JournalEntryListSerializer
        return JournalEntrySerializer

    def create(self, request, *args, **kwargs):
        """Create a new journal entry with lines."""
        serializer = JournalEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        db = get_current_db_alias()

        try:
            company = Company.objects.using(db).get(id=data['company'].id)
            journal = Journal.objects.using(db).get(id=data['journal'].id)

            lines_data = []
            for line in data['lines']:
                lines_data.append({
                    'account_id': line['account'].id,
                    'partner_id': line.get('partner', {}).id if line.get('partner') else None,
                    'description': line.get('description', ''),
                    'debit': line.get('debit', 0),
                    'credit': line.get('credit', 0),
                })

            entry = JournalEntryService.create_entry(
                company=company,
                journal=journal,
                date=data['date'],
                lines_data=lines_data,
                narration=data.get('narration', ''),
                entry_type=data.get('entry_type', 'manual'),
                user=request.user if request.user.is_authenticated else None,
                branch=data.get('branch'),
                db_alias=db,
            )

            # Refresh with full relations for response
            entry = (
                JournalEntry.objects.using(db)
                .select_related('journal', 'fiscal_year', 'user')
                .prefetch_related('lines', 'lines__account', 'lines__partner')
                .get(id=entry.id)
            )

            return Response(
                JournalEntrySerializer(entry).data,
                status=status.HTTP_201_CREATED,
            )

        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error creating journal entry: {e}")
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['post'])
    def post_entry(self, request, pk=None):
        """Post a draft journal entry."""
        db = get_current_db_alias()
        try:
            entry = JournalEntryService.post_entry(pk, db)
            entry = (
                JournalEntry.objects.using(db)
                .select_related('journal', 'fiscal_year', 'user')
                .prefetch_related('lines', 'lines__account', 'lines__partner')
                .get(id=entry.id)
            )
            return Response(JournalEntrySerializer(entry).data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a posted journal entry (creates reversal)."""
        db = get_current_db_alias()
        try:
            entry, reversal = JournalEntryService.cancel_entry(
                pk, request.user, db
            )
            return Response({
                'cancelled_entry': JournalEntrySerializer(
                    JournalEntry.objects.using(db)
                    .select_related('journal', 'fiscal_year', 'user')
                    .prefetch_related('lines', 'lines__account', 'lines__partner')
                    .get(id=entry.id)
                ).data,
                'reversal_entry': JournalEntrySerializer(
                    JournalEntry.objects.using(db)
                    .select_related('journal', 'fiscal_year', 'user')
                    .prefetch_related('lines', 'lines__account', 'lines__partner')
                    .get(id=reversal.id)
                ).data,
            })
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


# =============================================================================
# Report Views
# =============================================================================

@api_view(['GET'])
def trial_balance(request):
    """Trial Balance report."""
    company_id = request.query_params.get('company')
    as_of_date_str = request.query_params.get('as_of_date', str(date.today()))

    if not company_id:
        return Response({'error': 'company parameter is required'}, status=400)

    try:
        as_of_date = datetime.strptime(as_of_date_str, '%Y-%m-%d').date()
    except ValueError:
        return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

    result = ReportService.trial_balance(company_id, as_of_date)
    return Response(result)


@api_view(['GET'])
def profit_loss(request):
    """Profit & Loss report."""
    company_id = request.query_params.get('company')
    from_date_str = request.query_params.get('from_date')
    to_date_str = request.query_params.get('to_date')

    if not all([company_id, from_date_str, to_date_str]):
        return Response(
            {'error': 'company, from_date, and to_date parameters are required'},
            status=400,
        )

    try:
        from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
        to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()
    except ValueError:
        return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

    result = ReportService.profit_and_loss(company_id, from_date, to_date)
    return Response(result)


@api_view(['GET'])
def balance_sheet(request):
    """Balance Sheet report."""
    company_id = request.query_params.get('company')
    as_of_date_str = request.query_params.get('as_of_date', str(date.today()))

    if not company_id:
        return Response({'error': 'company parameter is required'}, status=400)

    try:
        as_of_date = datetime.strptime(as_of_date_str, '%Y-%m-%d').date()
    except ValueError:
        return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

    result = ReportService.balance_sheet(company_id, as_of_date)
    return Response(result)


@api_view(['GET'])
def general_ledger(request):
    """General Ledger report for a specific account."""
    company_id = request.query_params.get('company')
    account_code = request.query_params.get('account_code')
    from_date_str = request.query_params.get('from_date')
    to_date_str = request.query_params.get('to_date')

    if not all([company_id, account_code, from_date_str, to_date_str]):
        return Response(
            {'error': 'company, account_code, from_date, and to_date are required'},
            status=400,
        )

    try:
        from_date = datetime.strptime(from_date_str, '%Y-%m-%d').date()
        to_date = datetime.strptime(to_date_str, '%Y-%m-%d').date()
    except ValueError:
        return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

    try:
        result = ReportService.general_ledger(company_id, account_code, from_date, to_date)
        return Response(result)
    except ChartOfAccounts.DoesNotExist:
        return Response({'error': f'Account {account_code} not found'}, status=404)


@api_view(['GET'])
def day_book(request):
    """Day Book report — all entries for a specific date."""
    company_id = request.query_params.get('company')
    date_str = request.query_params.get('date', str(date.today()))

    if not company_id:
        return Response({'error': 'company parameter is required'}, status=400)

    try:
        report_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return Response({'error': 'Invalid date format. Use YYYY-MM-DD'}, status=400)

    result = ReportService.day_book(company_id, report_date)
    return Response(result)


@api_view(['GET'])
def account_balances(request):
    """Get current balance for all accounts."""
    company_id = request.query_params.get('company')

    if not company_id:
        return Response({'error': 'company parameter is required'}, status=400)

    result = ReportService.account_balances(company_id)
    return Response(result)
