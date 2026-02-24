from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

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


@admin.register(CompanyDatabaseRoute)
class CompanyDatabaseRouteAdmin(admin.ModelAdmin):
    list_display = ('company_code', 'db_name', 'db_host', 'db_port', 'created_at')
    search_fields = ('company_code', 'db_name')

    # Only show on 'routes' database in admin
    using = 'routes'

    def get_queryset(self, request):
        return super().get_queryset(request).using(self.using)

    def save_model(self, request, obj, form, change):
        obj.save(using=self.using)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'gst_number', 'phone', 'email')
    search_fields = ('name', 'code')


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'location', 'is_active')
    list_filter = ('is_active', 'company')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'company_code', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Company Info', {'fields': ('company', 'branch', 'company_code')}),
    )


@admin.register(Party)
class PartyAdmin(admin.ModelAdmin):
    list_display = ('name', 'party_type', 'gst_number', 'phone', 'is_active')
    list_filter = ('party_type', 'is_active')
    search_fields = ('name', 'gst_number')


@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'start_date', 'end_date', 'is_closed')
    list_filter = ('is_closed',)


@admin.register(AccountType)
class AccountTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'normal_balance', 'classification')


@admin.register(ChartOfAccounts)
class ChartOfAccountsAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'account_type', 'parent', 'is_system', 'is_active')
    list_filter = ('account_type', 'is_system', 'is_active')
    search_fields = ('code', 'name')


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'journal_type', 'is_active')
    list_filter = ('journal_type', 'is_active')


class JournalEntryLineInline(admin.TabularInline):
    model = JournalEntryLine
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('entry_number', 'date', 'journal', 'status', 'total_debit', 'total_credit')
    list_filter = ('status', 'journal', 'entry_type')
    search_fields = ('entry_number', 'narration')
    inlines = [JournalEntryLineInline]
    readonly_fields = ('hash', 'previous_hash', 'created_at', 'updated_at', 'posted_at')


@admin.register(JournalEntryLine)
class JournalEntryLineAdmin(admin.ModelAdmin):
    list_display = ('journal_entry', 'line_no', 'account', 'debit', 'credit')
    list_filter = ('is_reconciled',)
