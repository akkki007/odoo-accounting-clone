"""
Seed data definitions for Chart of Accounts, Account Types, and Journals.
Adapted from Odoo-style accounting for Indian jewellery business.
"""

ACCOUNT_TYPES = [
    {'code': 'ASSET', 'name': 'Assets', 'normal_balance': 'debit', 'classification': 'balance_sheet'},
    {'code': 'LIABILITY', 'name': 'Liabilities', 'normal_balance': 'credit', 'classification': 'balance_sheet'},
    {'code': 'EQUITY', 'name': 'Equity', 'normal_balance': 'credit', 'classification': 'balance_sheet'},
    {'code': 'INCOME', 'name': 'Income', 'normal_balance': 'credit', 'classification': 'profit_loss'},
    {'code': 'EXPENSE', 'name': 'Expenses', 'normal_balance': 'debit', 'classification': 'profit_loss'},
    {'code': 'COGS', 'name': 'Cost of Goods Sold', 'normal_balance': 'debit', 'classification': 'profit_loss'},
    {'code': 'CONTRA_REVENUE', 'name': 'Contra Revenue', 'normal_balance': 'debit', 'classification': 'profit_loss'},
]

# Chart of Accounts: (code, name, account_type_code, parent_code, is_system)
CHART_OF_ACCOUNTS = [
    # Assets
    ('1000', 'Assets', 'ASSET', None, True),
    ('1100', 'Cash in Hand', 'ASSET', '1000', True),
    ('1200', 'Bank Accounts', 'ASSET', '1000', True),
    ('1201', 'Primary Bank Account', 'ASSET', '1200', True),
    ('1300', 'Accounts Receivable', 'ASSET', '1000', True),
    ('1400', 'Inventory', 'ASSET', '1000', True),
    ('1401', 'Stock - Gold Jewellery', 'ASSET', '1400', True),
    ('1402', 'Stock - Silver Jewellery', 'ASSET', '1400', True),
    ('1403', 'Stock - Diamond Jewellery', 'ASSET', '1400', True),
    ('1404', 'Stock - Platinum Jewellery', 'ASSET', '1400', True),
    ('1405', 'Stock - Accessories', 'ASSET', '1400', True),
    ('1406', 'Stock - Raw Material', 'ASSET', '1400', True),
    ('1500', 'Customer Advances (Asset)', 'ASSET', '1000', True),
    ('1600', 'GST Input Credit', 'ASSET', '1000', True),
    ('1601', 'CGST Input Credit', 'ASSET', '1600', True),
    ('1602', 'SGST Input Credit', 'ASSET', '1600', True),
    ('1603', 'IGST Input Credit', 'ASSET', '1600', True),

    # Liabilities
    ('2000', 'Liabilities', 'LIABILITY', None, True),
    ('2100', 'Accounts Payable', 'LIABILITY', '2000', True),
    ('2200', 'GST Payable', 'LIABILITY', '2000', True),
    ('2201', 'CGST Payable', 'LIABILITY', '2200', True),
    ('2202', 'SGST Payable', 'LIABILITY', '2200', True),
    ('2203', 'IGST Payable', 'LIABILITY', '2200', True),
    ('2300', 'Customer Advances (Liability)', 'LIABILITY', '2000', True),
    ('2400', 'Sundry Creditors', 'LIABILITY', '2000', True),

    # Equity
    ('3000', 'Equity', 'EQUITY', None, True),
    ('3100', 'Capital Account', 'EQUITY', '3000', True),
    ('3200', 'Retained Earnings', 'EQUITY', '3000', True),

    # Revenue / Income
    ('4000', 'Revenue', 'INCOME', None, True),
    ('4001', 'Sales - Gold Jewellery', 'INCOME', '4000', True),
    ('4002', 'Sales - Silver Jewellery', 'INCOME', '4000', True),
    ('4003', 'Sales - Diamond Jewellery', 'INCOME', '4000', True),
    ('4004', 'Sales - Platinum Jewellery', 'INCOME', '4000', True),
    ('4005', 'Sales - Accessories', 'INCOME', '4000', True),
    ('4006', 'Sales - Making Charges', 'INCOME', '4000', True),
    ('4007', 'Sales - Stone Value', 'INCOME', '4000', True),
    ('4100', 'Other Income', 'INCOME', '4000', False),

    # Contra Revenue
    ('4500', 'Sales Returns & Allowances', 'CONTRA_REVENUE', None, True),

    # Cost of Goods Sold
    ('5000', 'Cost of Goods Sold', 'COGS', None, True),
    ('5001', 'COGS - Gold Jewellery', 'COGS', '5000', True),
    ('5002', 'COGS - Silver Jewellery', 'COGS', '5000', True),
    ('5003', 'COGS - Old Metal Purchase', 'COGS', '5000', True),

    # Expenses
    ('6000', 'Expenses', 'EXPENSE', None, True),
    ('6100', 'Salaries & Wages', 'EXPENSE', '6000', False),
    ('6200', 'Rent Expense', 'EXPENSE', '6000', False),
    ('6300', 'Utilities', 'EXPENSE', '6000', False),
    ('6400', 'Making Charges Paid', 'EXPENSE', '6000', False),
    ('6500', 'Hallmarking Charges', 'EXPENSE', '6000', False),
    ('6600', 'Miscellaneous Expenses', 'EXPENSE', '6000', False),
    ('6700', 'Round Off', 'EXPENSE', '6000', True),
]

JOURNALS = [
    {'code': 'SAL', 'name': 'Sales Journal', 'journal_type': 'SALE', 'sequence_prefix': 'SAL/'},
    {'code': 'SRT', 'name': 'Sales Return Journal', 'journal_type': 'SALE_RETURN', 'sequence_prefix': 'SRT/'},
    {'code': 'PUR', 'name': 'Purchase Journal', 'journal_type': 'PURCHASE', 'sequence_prefix': 'PUR/'},
    {'code': 'BNK', 'name': 'Bank Journal', 'journal_type': 'BANK', 'sequence_prefix': 'BNK/'},
    {'code': 'CSH', 'name': 'Cash Journal', 'journal_type': 'CASH', 'sequence_prefix': 'CSH/'},
    {'code': 'EXP', 'name': 'Expense Journal', 'journal_type': 'EXPENSE', 'sequence_prefix': 'EXP/'},
    {'code': 'GEN', 'name': 'General Journal', 'journal_type': 'GENERAL', 'sequence_prefix': 'GEN/'},
    {'code': 'OPN', 'name': 'Opening Balance Journal', 'journal_type': 'OPENING', 'sequence_prefix': 'OPN/'},
]
