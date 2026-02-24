from django.contrib.auth.models import AbstractUser
from django.db import models


# =============================================================================
# Multi-Tenancy Model (lives in 'routes' database)
# =============================================================================

class CompanyDatabaseRoute(models.Model):
    """Maps a company code to its dedicated PostgreSQL database credentials."""
    company_code = models.CharField(max_length=50, unique=True)
    db_name = models.CharField(max_length=100)
    db_user = models.CharField(max_length=100)
    db_password = models.CharField(max_length=255)
    db_host = models.CharField(max_length=255, default='localhost')
    db_port = models.CharField(max_length=10, default='5432')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'company_database_route'

    def __str__(self):
        return f"{self.company_code} → {self.db_name}"


# =============================================================================
# Foundation Models (live in company databases)
# =============================================================================

class Company(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    gst_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'company'
        verbose_name_plural = 'companies'

    def __str__(self):
        return f"{self.name} ({self.code})"


class Branch(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='branches')
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'branch'
        verbose_name_plural = 'branches'

    def __str__(self):
        return self.name


class User(AbstractUser):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, null=True, blank=True, related_name='users'
    )
    branch = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='users'
    )
    company_code = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'user'

    def __str__(self):
        return f"{self.username} ({self.company_code or 'no company'})"


class Party(models.Model):
    PARTY_TYPE_CHOICES = [
        ('customer', 'Customer'),
        ('supplier', 'Supplier'),
        ('both', 'Both'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='parties')
    name = models.CharField(max_length=255)
    party_type = models.CharField(max_length=10, choices=PARTY_TYPE_CHOICES, default='customer')
    gst_number = models.CharField(max_length=20, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'party'
        verbose_name_plural = 'parties'

    def __str__(self):
        return f"{self.name} ({self.party_type})"


# =============================================================================
# Accounting Models (live in company databases)
# =============================================================================

class FiscalYear(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='fiscal_years')
    name = models.CharField(max_length=20)  # "2025-26"
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)
    lock_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'fiscal_year'
        unique_together = ('company', 'name')
        indexes = [
            models.Index(fields=['company', 'start_date', 'end_date']),
        ]

    def __str__(self):
        return self.name


class AccountType(models.Model):
    BALANCE_DIRECTION_CHOICES = [
        ('debit', 'Debit'),
        ('credit', 'Credit'),
    ]

    code = models.CharField(max_length=20, unique=True)  # "ASSET", "LIABILITY", etc.
    name = models.CharField(max_length=50)  # "Assets", "Liabilities", etc.
    normal_balance = models.CharField(max_length=6, choices=BALANCE_DIRECTION_CHOICES)
    classification = models.CharField(
        max_length=20,
        choices=[
            ('balance_sheet', 'Balance Sheet'),
            ('profit_loss', 'Profit & Loss'),
        ],
        default='balance_sheet',
    )

    class Meta:
        db_table = 'account_type'

    def __str__(self):
        return f"{self.name} ({self.normal_balance})"


class ChartOfAccounts(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='accounts')
    code = models.CharField(max_length=20)  # "1100", "4001", etc.
    name = models.CharField(max_length=100)
    account_type = models.ForeignKey(AccountType, on_delete=models.PROTECT, related_name='accounts')
    parent = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='children'
    )
    is_system = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chart_of_accounts'
        unique_together = ('company', 'code')
        indexes = [
            models.Index(fields=['company', 'account_type']),
            models.Index(fields=['company', 'is_active']),
        ]
        ordering = ['code']
        verbose_name_plural = 'chart of accounts'

    def __str__(self):
        return f"{self.code} - {self.name}"


class Journal(models.Model):
    JOURNAL_TYPE_CHOICES = [
        ('SALE', 'Sales'),
        ('SALE_RETURN', 'Sales Return'),
        ('PURCHASE', 'Purchase'),
        ('BANK', 'Bank'),
        ('CASH', 'Cash'),
        ('EXPENSE', 'Expense'),
        ('GENERAL', 'General'),
        ('OPENING', 'Opening Balance'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='journals')
    code = models.CharField(max_length=10)  # "SAL", "PUR", "BNK", etc.
    name = models.CharField(max_length=50)
    journal_type = models.CharField(max_length=20, choices=JOURNAL_TYPE_CHOICES)
    default_debit_account = models.ForeignKey(
        ChartOfAccounts, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='default_debit_journals'
    )
    default_credit_account = models.ForeignKey(
        ChartOfAccounts, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='default_credit_journals'
    )
    is_active = models.BooleanField(default=True)
    sequence_prefix = models.CharField(max_length=10)  # "SAL/", "PUR/", etc.

    class Meta:
        db_table = 'journal'
        unique_together = ('company', 'code')

    def __str__(self):
        return f"{self.code} - {self.name}"


class JournalEntry(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('posted', 'Posted'),
        ('cancelled', 'Cancelled'),
    ]

    ENTRY_TYPE_CHOICES = [
        ('manual', 'Manual'),
        ('opening', 'Opening Balance'),
        ('closing', 'Closing Entry'),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='journal_entries')
    branch = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name='journal_entries'
    )
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='journal_entries'
    )
    journal = models.ForeignKey(Journal, on_delete=models.PROTECT, related_name='entries')
    fiscal_year = models.ForeignKey(
        FiscalYear, on_delete=models.PROTECT, null=True, blank=True, related_name='journal_entries'
    )

    entry_number = models.CharField(max_length=50, unique=True)  # "GEN/25-26/0001"
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    entry_type = models.CharField(max_length=10, choices=ENTRY_TYPE_CHOICES, default='manual')

    narration = models.TextField(blank=True, null=True)
    total_debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    # Integrity
    is_locked = models.BooleanField(default=False)
    hash = models.CharField(max_length=64, blank=True, null=True)
    previous_hash = models.CharField(max_length=64, blank=True, null=True)

    # Source document reference (for future ERP integration)
    source_model = models.CharField(max_length=50, null=True, blank=True)
    source_id = models.IntegerField(null=True, blank=True)
    source_voucher_no = models.CharField(max_length=100, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='cancelled_journal_entries'
    )

    class Meta:
        db_table = 'journal_entry'
        indexes = [
            models.Index(fields=['company', 'date']),
            models.Index(fields=['company', 'status']),
            models.Index(fields=['company', 'journal']),
            models.Index(fields=['company', 'fiscal_year']),
            models.Index(fields=['source_model', 'source_id']),
        ]
        ordering = ['-date', '-id']

    def __str__(self):
        return f"{self.entry_number} ({self.status})"


class JournalEntryLine(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='journal_entry_lines')
    journal_entry = models.ForeignKey(
        JournalEntry, on_delete=models.CASCADE, related_name='lines'
    )
    line_no = models.IntegerField()
    account = models.ForeignKey(
        ChartOfAccounts, on_delete=models.PROTECT, related_name='journal_lines'
    )
    partner = models.ForeignKey(
        Party, on_delete=models.SET_NULL, null=True, blank=True, related_name='journal_lines'
    )
    description = models.CharField(max_length=255, blank=True, null=True)
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    is_reconciled = models.BooleanField(default=False)
    reconciliation_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'journal_entry_line'
        unique_together = ('journal_entry', 'line_no')
        indexes = [
            models.Index(fields=['account', 'journal_entry']),
            models.Index(fields=['partner']),
        ]
        ordering = ['line_no']
        constraints = [
            models.CheckConstraint(
                check=~(models.Q(debit__gt=0) & models.Q(credit__gt=0)),
                name='line_not_both_debit_credit',
            ),
        ]

    def __str__(self):
        amount = self.debit if self.debit > 0 else self.credit
        side = 'Dr' if self.debit > 0 else 'Cr'
        return f"L{self.line_no}: {self.account.code} {side} {amount}"
