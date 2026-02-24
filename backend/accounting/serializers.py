from decimal import Decimal

from rest_framework import serializers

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
from accounting.thread_local import get_current_db_alias


class MultiDatabaseSerializer(serializers.ModelSerializer):
    """Base serializer that routes save operations to the correct company database."""

    def create(self, validated_data):
        db = get_current_db_alias()
        instance = self.Meta.model(**validated_data)
        instance.save(using=db)
        return instance

    def update(self, instance, validated_data):
        db = get_current_db_alias()
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save(using=db)
        return instance


# =============================================================================
# Foundation Serializers
# =============================================================================

class CompanySerializer(MultiDatabaseSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'code', 'gst_number', 'address', 'phone', 'email',
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class BranchSerializer(MultiDatabaseSerializer):
    class Meta:
        model = Branch
        fields = ['id', 'company', 'name', 'location', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class UserSerializer(MultiDatabaseSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name',
                  'company', 'branch', 'company_code', 'is_active']
        read_only_fields = ['id']
        extra_kwargs = {'password': {'write_only': True, 'required': False}}


class PartySerializer(MultiDatabaseSerializer):
    class Meta:
        model = Party
        fields = ['id', 'company', 'name', 'party_type', 'gst_number', 'phone',
                  'email', 'address', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


# =============================================================================
# Accounting Serializers
# =============================================================================

class FiscalYearSerializer(MultiDatabaseSerializer):
    class Meta:
        model = FiscalYear
        fields = ['id', 'company', 'name', 'start_date', 'end_date',
                  'is_closed', 'lock_date', 'created_at']
        read_only_fields = ['id', 'created_at']


class AccountTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountType
        fields = ['id', 'code', 'name', 'normal_balance', 'classification']


class ChartOfAccountsSerializer(MultiDatabaseSerializer):
    account_type_name = serializers.CharField(source='account_type.name', read_only=True)
    account_type_code = serializers.CharField(source='account_type.code', read_only=True)
    parent_code = serializers.CharField(source='parent.code', read_only=True, default=None)
    parent_name = serializers.CharField(source='parent.name', read_only=True, default=None)

    class Meta:
        model = ChartOfAccounts
        fields = ['id', 'company', 'code', 'name', 'account_type', 'account_type_name',
                  'account_type_code', 'parent', 'parent_code', 'parent_name',
                  'is_system', 'is_active', 'description', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ChartOfAccountsTreeSerializer(serializers.ModelSerializer):
    """Recursive serializer for COA tree structure."""
    children = serializers.SerializerMethodField()
    account_type_name = serializers.CharField(source='account_type.name', read_only=True)
    account_type_code = serializers.CharField(source='account_type.code', read_only=True)

    class Meta:
        model = ChartOfAccounts
        fields = ['id', 'code', 'name', 'account_type', 'account_type_name',
                  'account_type_code', 'is_system', 'is_active', 'description', 'children']

    def get_children(self, obj):
        children = obj.children.filter(is_active=True).select_related('account_type')
        return ChartOfAccountsTreeSerializer(children, many=True).data


class JournalSerializer(MultiDatabaseSerializer):
    default_debit_account_name = serializers.CharField(
        source='default_debit_account.name', read_only=True, default=None
    )
    default_credit_account_name = serializers.CharField(
        source='default_credit_account.name', read_only=True, default=None
    )

    class Meta:
        model = Journal
        fields = ['id', 'company', 'code', 'name', 'journal_type',
                  'default_debit_account', 'default_debit_account_name',
                  'default_credit_account', 'default_credit_account_name',
                  'is_active', 'sequence_prefix']
        read_only_fields = ['id']


class JournalEntryLineSerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source='account.code', read_only=True)
    account_name = serializers.CharField(source='account.name', read_only=True)
    partner_name = serializers.CharField(source='partner.name', read_only=True, default=None)

    class Meta:
        model = JournalEntryLine
        fields = ['id', 'line_no', 'account', 'account_code', 'account_name',
                  'partner', 'partner_name', 'description', 'debit', 'credit',
                  'is_reconciled', 'reconciliation_date']
        read_only_fields = ['id', 'line_no']


class JournalEntrySerializer(serializers.ModelSerializer):
    lines = JournalEntryLineSerializer(many=True)
    journal_name = serializers.CharField(source='journal.name', read_only=True)
    journal_code = serializers.CharField(source='journal.code', read_only=True)
    fiscal_year_name = serializers.CharField(source='fiscal_year.name', read_only=True, default=None)
    user_name = serializers.CharField(source='user.username', read_only=True, default=None)

    class Meta:
        model = JournalEntry
        fields = ['id', 'company', 'branch', 'user', 'journal', 'journal_name',
                  'journal_code', 'fiscal_year', 'fiscal_year_name',
                  'entry_number', 'date', 'status', 'entry_type',
                  'narration', 'total_debit', 'total_credit',
                  'is_locked', 'hash',
                  'source_model', 'source_id', 'source_voucher_no',
                  'created_at', 'updated_at', 'posted_at',
                  'cancelled_at', 'cancelled_by', 'user_name', 'lines']
        read_only_fields = ['id', 'entry_number', 'total_debit', 'total_credit',
                            'status', 'is_locked', 'hash',
                            'created_at', 'updated_at', 'posted_at',
                            'cancelled_at', 'cancelled_by']

    def validate_lines(self, lines_data):
        if len(lines_data) < 2:
            raise serializers.ValidationError("At least 2 lines are required.")

        total_debit = sum(Decimal(str(l.get('debit', 0))) for l in lines_data)
        total_credit = sum(Decimal(str(l.get('credit', 0))) for l in lines_data)

        if total_debit != total_credit:
            raise serializers.ValidationError(
                f"Entry must be balanced. Debit: {total_debit}, Credit: {total_credit}"
            )

        if total_debit == 0:
            raise serializers.ValidationError("Entry total cannot be zero.")

        for i, line in enumerate(lines_data):
            d = Decimal(str(line.get('debit', 0)))
            c = Decimal(str(line.get('credit', 0)))
            if d > 0 and c > 0:
                raise serializers.ValidationError(
                    f"Line {i + 1}: cannot have both debit and credit."
                )
            if d < 0 or c < 0:
                raise serializers.ValidationError(
                    f"Line {i + 1}: amounts cannot be negative."
                )

        return lines_data


class JournalEntryListSerializer(serializers.ModelSerializer):
    """Lighter serializer for list views (no nested lines)."""
    journal_name = serializers.CharField(source='journal.name', read_only=True)
    journal_code = serializers.CharField(source='journal.code', read_only=True)
    fiscal_year_name = serializers.CharField(source='fiscal_year.name', read_only=True, default=None)

    class Meta:
        model = JournalEntry
        fields = ['id', 'entry_number', 'date', 'journal', 'journal_name',
                  'journal_code', 'status', 'entry_type', 'narration',
                  'total_debit', 'total_credit', 'fiscal_year_name', 'created_at']


# =============================================================================
# Auth Serializers
# =============================================================================

class VerifyCompanySerializer(serializers.Serializer):
    company_code = serializers.CharField(max_length=50)


class CreateCompanySerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=200)
    company_code = serializers.CharField(max_length=50)
    admin_username = serializers.CharField(max_length=150)
    admin_password = serializers.CharField(max_length=128)
    admin_email = serializers.EmailField(required=False, default='')
    gst_number = serializers.CharField(max_length=20, required=False, default='')
    address = serializers.CharField(required=False, default='')
    phone = serializers.CharField(max_length=20, required=False, default='')


class LoginSerializer(serializers.Serializer):
    company_code = serializers.CharField(max_length=50)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128)
