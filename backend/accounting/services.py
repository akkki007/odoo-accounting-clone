import hashlib
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from accounting.models import (
    ChartOfAccounts,
    FiscalYear,
    JournalEntry,
    JournalEntryLine,
)
from accounting.thread_local import get_current_db_alias


class JournalEntryService:
    """Core service for creating, posting, and cancelling journal entries."""

    @staticmethod
    def get_next_entry_number(journal, fiscal_year, db_alias=None):
        """Generate the next sequential entry number for a journal + fiscal year."""
        db = db_alias or get_current_db_alias()
        prefix = f"{journal.sequence_prefix}{fiscal_year.name}/"

        last_entry = (
            JournalEntry.objects.using(db)
            .filter(entry_number__startswith=prefix)
            .order_by('-entry_number')
            .first()
        )

        if last_entry:
            last_num = int(last_entry.entry_number.split('/')[-1])
            next_num = last_num + 1
        else:
            next_num = 1

        return f"{prefix}{next_num:04d}"

    @staticmethod
    def get_fiscal_year_for_date(company, entry_date, db_alias=None):
        """Find the fiscal year that contains the given date."""
        db = db_alias or get_current_db_alias()
        return FiscalYear.objects.using(db).filter(
            company=company,
            start_date__lte=entry_date,
            end_date__gte=entry_date,
            is_closed=False,
        ).first()

    @staticmethod
    def validate_lock_date(fiscal_year, entry_date):
        """Check if the entry date is after the fiscal year's lock date."""
        if fiscal_year and fiscal_year.lock_date and entry_date <= fiscal_year.lock_date:
            raise ValueError(
                f"Cannot create entries on or before the lock date "
                f"({fiscal_year.lock_date})"
            )

    @staticmethod
    def create_entry(company, journal, date, lines_data, narration='',
                     entry_type='manual', user=None, branch=None, db_alias=None):
        """
        Create a journal entry with lines. Validates balance before saving.

        lines_data: list of dicts with keys:
            account_id, debit, credit, description (optional), partner_id (optional)
        """
        db = db_alias or get_current_db_alias()

        # Validate lines balance
        total_debit = sum(Decimal(str(l.get('debit', 0))) for l in lines_data)
        total_credit = sum(Decimal(str(l.get('credit', 0))) for l in lines_data)

        if total_debit != total_credit:
            raise ValueError(
                f"Entry is not balanced: debit={total_debit}, credit={total_credit}"
            )

        if total_debit == 0:
            raise ValueError("Journal entry must have non-zero amounts")

        if len(lines_data) < 2:
            raise ValueError("Journal entry must have at least 2 lines")

        # Validate no line has both debit and credit
        for i, line in enumerate(lines_data):
            d = Decimal(str(line.get('debit', 0)))
            c = Decimal(str(line.get('credit', 0)))
            if d > 0 and c > 0:
                raise ValueError(f"Line {i + 1}: cannot have both debit and credit")

        # Get fiscal year
        fiscal_year = JournalEntryService.get_fiscal_year_for_date(company, date, db)
        if not fiscal_year:
            raise ValueError(f"No open fiscal year found for date {date}")

        # Check lock date
        JournalEntryService.validate_lock_date(fiscal_year, date)

        # Generate entry number
        entry_number = JournalEntryService.get_next_entry_number(journal, fiscal_year, db)

        with transaction.atomic(using=db):
            entry = JournalEntry(
                company=company,
                branch=branch,
                user=user,
                journal=journal,
                fiscal_year=fiscal_year,
                entry_number=entry_number,
                date=date,
                entry_type=entry_type,
                narration=narration,
                total_debit=total_debit,
                total_credit=total_credit,
            )
            entry.save(using=db)

            for i, line_data in enumerate(lines_data):
                JournalEntryLine(
                    company=company,
                    journal_entry=entry,
                    line_no=i + 1,
                    account_id=line_data['account_id'],
                    partner_id=line_data.get('partner_id'),
                    description=line_data.get('description', ''),
                    debit=Decimal(str(line_data.get('debit', 0))),
                    credit=Decimal(str(line_data.get('credit', 0))),
                ).save(using=db)

        return entry

    @staticmethod
    def post_entry(entry_id, db_alias=None):
        """Post a draft journal entry. Computes hash chain."""
        db = db_alias or get_current_db_alias()

        entry = JournalEntry.objects.using(db).get(id=entry_id)

        if entry.status != 'draft':
            raise ValueError(f"Can only post draft entries. Current status: {entry.status}")

        if entry.is_locked:
            raise ValueError("Cannot modify a locked entry")

        # Get previous hash for chain
        previous_entry = (
            JournalEntry.objects.using(db)
            .filter(company=entry.company, status='posted')
            .order_by('-posted_at', '-id')
            .first()
        )
        previous_hash = previous_entry.hash if previous_entry else '0' * 64

        # Compute hash
        hash_input = (
            f"{entry.entry_number}|{entry.date}|{entry.total_debit}|"
            f"{entry.total_credit}|{previous_hash}"
        )
        entry_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        entry.status = 'posted'
        entry.posted_at = timezone.now()
        entry.hash = entry_hash
        entry.previous_hash = previous_hash
        entry.save(using=db)

        return entry

    @staticmethod
    def cancel_entry(entry_id, cancelled_by_user, db_alias=None):
        """
        Cancel a posted entry by creating a reversal entry
        (swaps debits and credits).
        """
        db = db_alias or get_current_db_alias()

        entry = JournalEntry.objects.using(db).select_related(
            'company', 'journal', 'fiscal_year'
        ).get(id=entry_id)

        if entry.status != 'posted':
            raise ValueError(f"Can only cancel posted entries. Current status: {entry.status}")

        if entry.is_locked:
            raise ValueError("Cannot cancel a locked entry")

        lines = JournalEntryLine.objects.using(db).filter(journal_entry=entry)

        # Create reversal lines (swap debit/credit)
        reversal_lines = []
        for line in lines:
            reversal_lines.append({
                'account_id': line.account_id,
                'partner_id': line.partner_id,
                'description': f"Reversal: {line.description or ''}",
                'debit': line.credit,
                'credit': line.debit,
            })

        # Create reversal entry
        reversal = JournalEntryService.create_entry(
            company=entry.company,
            journal=entry.journal,
            date=timezone.now().date(),
            lines_data=reversal_lines,
            narration=f"Reversal of {entry.entry_number}",
            entry_type=entry.entry_type,
            user=cancelled_by_user,
            branch=entry.branch,
            db_alias=db,
        )

        # Auto-post the reversal
        JournalEntryService.post_entry(reversal.id, db)

        # Mark original as cancelled
        entry.status = 'cancelled'
        entry.cancelled_at = timezone.now()
        entry.cancelled_by = cancelled_by_user
        entry.save(using=db)

        return entry, reversal


class ReportService:
    """Service for generating financial reports from posted journal entries."""

    @staticmethod
    def _get_posted_lines(company_id, db_alias=None):
        """Base queryset for posted journal entry lines."""
        db = db_alias or get_current_db_alias()
        return (
            JournalEntryLine.objects.using(db)
            .filter(
                company_id=company_id,
                journal_entry__status='posted',
            )
            .select_related('account', 'account__account_type')
        )

    @staticmethod
    def trial_balance(company_id, as_of_date, db_alias=None):
        """
        Trial Balance: aggregate debits and credits per account
        for all posted entries up to as_of_date.
        """
        db = db_alias or get_current_db_alias()
        lines = ReportService._get_posted_lines(company_id, db).filter(
            journal_entry__date__lte=as_of_date
        )

        account_totals = (
            lines.values(
                'account__id',
                'account__code',
                'account__name',
                'account__account_type__code',
                'account__account_type__name',
                'account__account_type__normal_balance',
            )
            .annotate(
                total_debit=Coalesce(Sum('debit'), Value(Decimal('0'))),
                total_credit=Coalesce(Sum('credit'), Value(Decimal('0'))),
            )
            .order_by('account__code')
        )

        accounts = []
        grand_debit = Decimal('0')
        grand_credit = Decimal('0')

        for row in account_totals:
            net = row['total_debit'] - row['total_credit']
            normal = row['account__account_type__normal_balance']

            if normal == 'debit':
                debit_balance = max(net, Decimal('0'))
                credit_balance = max(-net, Decimal('0'))
            else:
                credit_balance = max(-net, Decimal('0'))
                debit_balance = max(net, Decimal('0'))

            # Only include accounts with activity
            if row['total_debit'] != 0 or row['total_credit'] != 0:
                accounts.append({
                    'account_id': row['account__id'],
                    'code': row['account__code'],
                    'name': row['account__name'],
                    'account_type': row['account__account_type__name'],
                    'account_type_code': row['account__account_type__code'],
                    'total_debit': row['total_debit'],
                    'total_credit': row['total_credit'],
                    'debit_balance': debit_balance,
                    'credit_balance': credit_balance,
                })
                grand_debit += debit_balance
                grand_credit += credit_balance

        return {
            'as_of_date': str(as_of_date),
            'accounts': accounts,
            'total_debits': grand_debit,
            'total_credits': grand_credit,
            'is_balanced': grand_debit == grand_credit,
        }

    @staticmethod
    def profit_and_loss(company_id, from_date, to_date, db_alias=None):
        """
        Profit & Loss: Income - Expenses for a period.
        Includes Income, Expense, COGS, and Contra Revenue accounts.
        """
        db = db_alias or get_current_db_alias()
        pl_type_codes = ['INCOME', 'EXPENSE', 'COGS', 'CONTRA_REVENUE']

        lines = ReportService._get_posted_lines(company_id, db).filter(
            journal_entry__date__gte=from_date,
            journal_entry__date__lte=to_date,
            account__account_type__code__in=pl_type_codes,
        )

        account_totals = (
            lines.values(
                'account__id',
                'account__code',
                'account__name',
                'account__account_type__code',
                'account__account_type__name',
                'account__account_type__normal_balance',
            )
            .annotate(
                total_debit=Coalesce(Sum('debit'), Value(Decimal('0'))),
                total_credit=Coalesce(Sum('credit'), Value(Decimal('0'))),
            )
            .order_by('account__code')
        )

        income_items = []
        expense_items = []
        cogs_items = []
        total_income = Decimal('0')
        total_expenses = Decimal('0')
        total_cogs = Decimal('0')

        for row in account_totals:
            net = row['total_credit'] - row['total_debit']
            type_code = row['account__account_type__code']

            item = {
                'account_id': row['account__id'],
                'code': row['account__code'],
                'name': row['account__name'],
                'amount': abs(net),
            }

            if type_code == 'INCOME':
                item['amount'] = net  # Credit balance = positive income
                income_items.append(item)
                total_income += net
            elif type_code == 'CONTRA_REVENUE':
                item['amount'] = row['total_debit'] - row['total_credit']
                income_items.append(item)
                total_income -= item['amount']
            elif type_code == 'COGS':
                item['amount'] = row['total_debit'] - row['total_credit']
                cogs_items.append(item)
                total_cogs += item['amount']
            elif type_code == 'EXPENSE':
                item['amount'] = row['total_debit'] - row['total_credit']
                expense_items.append(item)
                total_expenses += item['amount']

        gross_profit = total_income - total_cogs
        net_profit = gross_profit - total_expenses

        return {
            'from_date': str(from_date),
            'to_date': str(to_date),
            'income': income_items,
            'total_income': total_income,
            'cogs': cogs_items,
            'total_cogs': total_cogs,
            'gross_profit': gross_profit,
            'expenses': expense_items,
            'total_expenses': total_expenses,
            'net_profit': net_profit,
        }

    @staticmethod
    def balance_sheet(company_id, as_of_date, db_alias=None):
        """
        Balance Sheet: Assets = Liabilities + Equity (as of a date).
        Current year earnings (P&L) added to Equity.
        """
        db = db_alias or get_current_db_alias()
        bs_type_codes = ['ASSET', 'LIABILITY', 'EQUITY']

        lines = ReportService._get_posted_lines(company_id, db).filter(
            journal_entry__date__lte=as_of_date,
            account__account_type__code__in=bs_type_codes,
        )

        account_totals = (
            lines.values(
                'account__id',
                'account__code',
                'account__name',
                'account__account_type__code',
                'account__account_type__name',
                'account__account_type__normal_balance',
            )
            .annotate(
                total_debit=Coalesce(Sum('debit'), Value(Decimal('0'))),
                total_credit=Coalesce(Sum('credit'), Value(Decimal('0'))),
            )
            .order_by('account__code')
        )

        assets = []
        liabilities = []
        equity = []
        total_assets = Decimal('0')
        total_liabilities = Decimal('0')
        total_equity = Decimal('0')

        for row in account_totals:
            type_code = row['account__account_type__code']
            normal = row['account__account_type__normal_balance']

            if normal == 'debit':
                balance = row['total_debit'] - row['total_credit']
            else:
                balance = row['total_credit'] - row['total_debit']

            item = {
                'account_id': row['account__id'],
                'code': row['account__code'],
                'name': row['account__name'],
                'balance': balance,
            }

            if type_code == 'ASSET':
                assets.append(item)
                total_assets += balance
            elif type_code == 'LIABILITY':
                liabilities.append(item)
                total_liabilities += balance
            elif type_code == 'EQUITY':
                equity.append(item)
                total_equity += balance

        # Calculate current year earnings from P&L accounts
        fiscal_year = FiscalYear.objects.using(db).filter(
            company_id=company_id,
            start_date__lte=as_of_date,
            end_date__gte=as_of_date,
        ).first()

        current_year_earnings = Decimal('0')
        if fiscal_year:
            pl_data = ReportService.profit_and_loss(
                company_id, fiscal_year.start_date, as_of_date, db
            )
            current_year_earnings = pl_data['net_profit']

        total_equity += current_year_earnings

        return {
            'as_of_date': str(as_of_date),
            'assets': assets,
            'total_assets': total_assets,
            'liabilities': liabilities,
            'total_liabilities': total_liabilities,
            'equity': equity,
            'current_year_earnings': current_year_earnings,
            'total_equity': total_equity,
            'total_liabilities_and_equity': total_liabilities + total_equity,
            'is_balanced': total_assets == (total_liabilities + total_equity),
        }

    @staticmethod
    def general_ledger(company_id, account_code, from_date, to_date, db_alias=None):
        """
        General Ledger: all transactions for a specific account with running balance.
        """
        db = db_alias or get_current_db_alias()

        account = ChartOfAccounts.objects.using(db).get(
            company_id=company_id, code=account_code
        )

        # Opening balance: sum of all posted lines before from_date
        opening_lines = ReportService._get_posted_lines(company_id, db).filter(
            account=account,
            journal_entry__date__lt=from_date,
        )
        opening_agg = opening_lines.aggregate(
            total_debit=Coalesce(Sum('debit'), Value(Decimal('0'))),
            total_credit=Coalesce(Sum('credit'), Value(Decimal('0'))),
        )

        if account.account_type.normal_balance == 'debit':
            opening_balance = opening_agg['total_debit'] - opening_agg['total_credit']
        else:
            opening_balance = opening_agg['total_credit'] - opening_agg['total_debit']

        # Transactions in period
        period_lines = (
            ReportService._get_posted_lines(company_id, db)
            .filter(
                account=account,
                journal_entry__date__gte=from_date,
                journal_entry__date__lte=to_date,
            )
            .select_related('journal_entry', 'journal_entry__journal', 'partner')
            .order_by('journal_entry__date', 'journal_entry__id', 'line_no')
        )

        transactions = []
        running_balance = opening_balance

        for line in period_lines:
            if account.account_type.normal_balance == 'debit':
                running_balance += line.debit - line.credit
            else:
                running_balance += line.credit - line.debit

            transactions.append({
                'date': str(line.journal_entry.date),
                'entry_number': line.journal_entry.entry_number,
                'journal': line.journal_entry.journal.name,
                'narration': line.journal_entry.narration or '',
                'description': line.description or '',
                'partner': line.partner.name if line.partner else None,
                'debit': line.debit,
                'credit': line.credit,
                'balance': running_balance,
            })

        closing_balance = running_balance

        return {
            'account_code': account_code,
            'account_name': account.name,
            'account_type': account.account_type.name,
            'normal_balance': account.account_type.normal_balance,
            'from_date': str(from_date),
            'to_date': str(to_date),
            'opening_balance': opening_balance,
            'transactions': transactions,
            'closing_balance': closing_balance,
            'total_debit': sum(t['debit'] for t in transactions),
            'total_credit': sum(t['credit'] for t in transactions),
        }

    @staticmethod
    def day_book(company_id, date, db_alias=None):
        """Day Book: all posted journal entries for a specific date."""
        db = db_alias or get_current_db_alias()

        entries = (
            JournalEntry.objects.using(db)
            .filter(company_id=company_id, date=date, status='posted')
            .select_related('journal', 'user', 'fiscal_year')
            .prefetch_related(
                'lines', 'lines__account', 'lines__partner'
            )
            .order_by('id')
        )

        result = []
        for entry in entries:
            lines = []
            for line in entry.lines.all():
                lines.append({
                    'line_no': line.line_no,
                    'account_code': line.account.code,
                    'account_name': line.account.name,
                    'partner': line.partner.name if line.partner else None,
                    'description': line.description or '',
                    'debit': line.debit,
                    'credit': line.credit,
                })

            result.append({
                'id': entry.id,
                'entry_number': entry.entry_number,
                'date': str(entry.date),
                'journal': entry.journal.name,
                'journal_code': entry.journal.code,
                'narration': entry.narration or '',
                'total_debit': entry.total_debit,
                'total_credit': entry.total_credit,
                'user': entry.user.username if entry.user else None,
                'lines': lines,
            })

        day_total_debit = sum(e['total_debit'] for e in result)
        day_total_credit = sum(e['total_credit'] for e in result)

        return {
            'date': str(date),
            'entries': result,
            'total_entries': len(result),
            'day_total_debit': day_total_debit,
            'day_total_credit': day_total_credit,
        }

    @staticmethod
    def account_balances(company_id, db_alias=None):
        """Get current balance for all active accounts."""
        db = db_alias or get_current_db_alias()

        lines = ReportService._get_posted_lines(company_id, db)

        account_totals = (
            lines.values(
                'account__id',
                'account__code',
                'account__name',
                'account__account_type__code',
                'account__account_type__name',
                'account__account_type__normal_balance',
            )
            .annotate(
                total_debit=Coalesce(Sum('debit'), Value(Decimal('0'))),
                total_credit=Coalesce(Sum('credit'), Value(Decimal('0'))),
            )
            .order_by('account__code')
        )

        accounts = []
        for row in account_totals:
            normal = row['account__account_type__normal_balance']
            if normal == 'debit':
                balance = row['total_debit'] - row['total_credit']
            else:
                balance = row['total_credit'] - row['total_debit']

            accounts.append({
                'account_id': row['account__id'],
                'code': row['account__code'],
                'name': row['account__name'],
                'account_type': row['account__account_type__name'],
                'balance': balance,
            })

        return {'accounts': accounts}
