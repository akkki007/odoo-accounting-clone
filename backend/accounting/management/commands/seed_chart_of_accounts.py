from datetime import date

from django.core.management.base import BaseCommand

from accounting.models import AccountType, ChartOfAccounts, Company, FiscalYear, Journal
from accounting.seed_data import ACCOUNT_TYPES, CHART_OF_ACCOUNTS, JOURNALS


class Command(BaseCommand):
    help = 'Seed chart of accounts, journals, account types, and fiscal year for a company'

    def add_arguments(self, parser):
        parser.add_argument('--company-code', type=str, required=True)
        parser.add_argument('--database', type=str, default='default')

    def handle(self, *args, **options):
        company_code = options['company_code']
        db = options['database']

        # Seed account types (these are global, but stored per-db since we're multi-tenant)
        self.stdout.write('Seeding account types...')
        account_type_map = {}
        for at_data in ACCOUNT_TYPES:
            at, created = AccountType.objects.using(db).get_or_create(
                code=at_data['code'],
                defaults={
                    'name': at_data['name'],
                    'normal_balance': at_data['normal_balance'],
                    'classification': at_data['classification'],
                },
            )
            account_type_map[at_data['code']] = at
            if created:
                self.stdout.write(f'  Created: {at}')

        # Get or create company
        company = Company.objects.using(db).filter(code=company_code).first()
        if not company:
            self.stderr.write(f'Company {company_code} not found in database {db}')
            return

        # Seed chart of accounts
        self.stdout.write('Seeding chart of accounts...')
        coa_map = {}
        for code, name, type_code, parent_code, is_system in CHART_OF_ACCOUNTS:
            parent = coa_map.get(parent_code) if parent_code else None
            account, created = ChartOfAccounts.objects.using(db).get_or_create(
                company=company,
                code=code,
                defaults={
                    'name': name,
                    'account_type': account_type_map[type_code],
                    'parent': parent,
                    'is_system': is_system,
                },
            )
            coa_map[code] = account
            if created:
                self.stdout.write(f'  Created: {account}')

        # Seed journals
        self.stdout.write('Seeding journals...')
        for j_data in JOURNALS:
            journal, created = Journal.objects.using(db).get_or_create(
                company=company,
                code=j_data['code'],
                defaults={
                    'name': j_data['name'],
                    'journal_type': j_data['journal_type'],
                    'sequence_prefix': j_data['sequence_prefix'],
                },
            )
            if created:
                self.stdout.write(f'  Created: {journal}')

        # Seed current fiscal year (Indian: April to March)
        self.stdout.write('Seeding fiscal year...')
        today = date.today()
        if today.month >= 4:
            fy_start = date(today.year, 4, 1)
            fy_end = date(today.year + 1, 3, 31)
            fy_name = f"{today.year}-{str(today.year + 1)[2:]}"
        else:
            fy_start = date(today.year - 1, 4, 1)
            fy_end = date(today.year, 3, 31)
            fy_name = f"{today.year - 1}-{str(today.year)[2:]}"

        fy, created = FiscalYear.objects.using(db).get_or_create(
            company=company,
            name=fy_name,
            defaults={
                'start_date': fy_start,
                'end_date': fy_end,
            },
        )
        if created:
            self.stdout.write(f'  Created fiscal year: {fy}')

        self.stdout.write(self.style.SUCCESS(
            f'Seed complete for company {company_code}: '
            f'{len(ACCOUNT_TYPES)} account types, '
            f'{len(CHART_OF_ACCOUNTS)} accounts, '
            f'{len(JOURNALS)} journals, '
            f'1 fiscal year'
        ))
