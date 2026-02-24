# Odoo Accounting MVP — Complete Documentation

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Multi-Tenancy Flow](#multi-tenancy-flow)
4. [Authentication Flow](#authentication-flow)
5. [Data Models](#data-models)
6. [Complete Application Flow](#complete-application-flow)
7. [API Endpoints](#api-endpoints)
8. [Frontend Pages & Routing](#frontend-pages--routing)
9. [Reports](#reports)
10. [Seed Data (Indian Chart of Accounts)](#seed-data-indian-chart-of-accounts)
11. [Audit & Issues Report](#audit--issues-report)
12. [Tech Stack](#tech-stack)

---

## Overview

This is a **multi-tenant double-entry accounting system** inspired by Odoo, built as an MVP. Each company gets its own isolated PostgreSQL database. The system follows the Indian accounting standard with a pre-seeded Chart of Accounts, GST-aware account structure, and Indian fiscal year (April–March).

**Core Capabilities:**
- Company creation with automatic database provisioning
- Double-entry journal entries with debit/credit validation
- Entry lifecycle: Draft → Posted → Cancelled (with reversal)
- Hash-chain audit trail on posted entries (SHA-256)
- Financial reports: Trial Balance, P&L, Balance Sheet, General Ledger, Day Book
- Hierarchical Chart of Accounts with parent-child relationships
- Multi-journal support (Sales, Purchase, Bank, Cash, Expense, General, Opening)
- Fiscal year management with lock dates

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (React + Vite)                 │
│  React 19 · TypeScript · Tailwind 4 · shadcn/ui · Axios    │
│  Port: 5173                                                 │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP (JWT Bearer)
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                  BACKEND (Django REST Framework)             │
│  Django 5 · DRF · SimpleJWT · PostgreSQL                    │
│  Port: 8000                                                 │
│                                                             │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐     │
│  │  Middleware  │→ │    Views     │→ │   Services     │     │
│  │ (JWT Parse  │  │ (HTTP layer) │  │ (Business      │     │
│  │  DB Route)  │  │              │  │  Logic)        │     │
│  └─────────────┘  └──────────────┘  └────────────────┘     │
│          │                                    │             │
│          ▼                                    ▼             │
│  ┌──────────────────────────────────────────────────┐       │
│  │             Database Router                       │       │
│  │  CompanyDatabaseRoute → routes DB                 │       │
│  │  Accounting models    → company_xxx DB            │       │
│  │  Auth/Session models  → default DB                │       │
│  └──────────────────────────────────────────────────┘       │
└──────────────────────────┬──────────────────────────────────┘
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────────┐
│  routes DB   │  │  default DB  │  │ company_xxx DB   │
│              │  │              │  │ (per tenant)     │
│ Company      │  │ Django       │  │                  │
│ Database     │  │ internals    │  │ Company, Users,  │
│ Route table  │  │              │  │ CoA, Journals,   │
│              │  │              │  │ Entries, Lines,  │
│              │  │              │  │ FiscalYears,     │
│              │  │              │  │ Parties, etc.    │
└──────────────┘  └──────────────┘  └──────────────────┘
```

### Backend Layer Responsibilities

| Layer | Files | Role |
|-------|-------|------|
| **Models** | `accounting/models.py` | Database schema, constraints, relationships |
| **Serializers** | `accounting/serializers.py` | Validation, data transformation, nested writes |
| **Views** | `accounting/views.py` | HTTP handling, permissions, request/response |
| **Services** | `accounting/services.py` | Core business logic (entry creation, posting, reports) |
| **Middleware** | `accounting/middleware.py` | JWT extraction, database routing per request |
| **DB Router** | `accounting/db_router.py` | Directs ORM queries to correct database |
| **Thread Local** | `accounting/thread_local.py` | Stores current DB alias per thread |

---

## Multi-Tenancy Flow

This system uses **database-per-tenant** isolation. Each company gets a completely separate PostgreSQL database.

```
1. Admin calls POST /api/create-company/
   ├── Creates new PostgreSQL database: "company_{code}"
   ├── Inserts route record in "routes" database
   ├── Runs Django migrations on new database
   ├── Creates Company record in new database
   ├── Creates admin User in new database1
   └── Seeds Chart of Accounts, Journals, Fiscal Year

2. On every authenticated request:
   ├── Middleware extracts JWT from Authorization header
   ├── Decodes company_code claim from JWT
   ├── Looks up CompanyDatabaseRoute in "routes" DB
   ├── Registers database connection if not cached
   ├── Sets thread-local db_alias = "company_{code}"
   └── All ORM queries use .using(db_alias)

3. Database Router enforces:
   ├── CompanyDatabaseRoute → always "routes" DB
   ├── Accounting models → thread-local db_alias
   └── Django auth/session → "default" DB
```

**Key file: `accounting/middleware.py` — DatabaseRoutingMiddleware**
- Exempt paths: `/api/auth/`, `/admin/`, `/api/token/`
- Falls back gracefully if no JWT present
- Cleans up thread-local in `finally` block

---

## Authentication Flow

```
┌──────────┐         ┌──────────┐         ┌──────────┐
│  Client  │         │  Server  │         │    DB    │
└────┬─────┘         └────┬─────┘         └────┬─────┘
     │                     │                    │
     │  POST /verify-company/                   │
     │  { company_code }   │                    │
     │────────────────────>│  Query routes DB   │
     │                     │───────────────────>│
     │                     │  { valid: true }   │
     │<────────────────────│<───────────────────│
     │                     │                    │
     │  POST /login/       │                    │
     │  { company_code,    │                    │
     │    username,        │  Setup company DB  │
     │    password }       │  connection        │
     │────────────────────>│───────────────────>│
     │                     │  Find user, check  │
     │                     │  password          │
     │                     │<───────────────────│
     │  { access, refresh, │                    │
     │    user, company }  │                    │
     │<────────────────────│                    │
     │                     │                    │
     │  GET /api/journals/ │                    │
     │  Authorization:     │                    │
     │  Bearer <token>     │  Middleware:        │
     │────────────────────>│  extract company,  │
     │                     │  route to DB       │
     │                     │───────────────────>│
     │  { results: [...] } │                    │
     │<────────────────────│<───────────────────│
```

**JWT Custom Claims:**
- `company_code` — used by middleware for database routing
- `username` — used for audit trail

**Token Lifecycle:**
- Access token: 1 day
- Refresh token: 7 days (rotated on use)
- Frontend auto-refreshes on 401 response (`lib/api.ts` interceptor)

---

## Data Models

### Entity Relationship

```
CompanyDatabaseRoute (routes DB)
  └── Maps company_code → database credentials

Company (per-tenant DB)
  ├── Branch[] ──────────────────┐
  ├── User[] (extends Django     │
  │   AbstractUser)              │
  │     └── FK → Company         │
  │     └── FK → Branch ─────────┘
  ├── Party[] (customer/supplier/both)
  ├── FiscalYear[]
  │     └── start_date, end_date, is_closed, lock_date
  ├── ChartOfAccounts[] (hierarchical)
  │     ├── FK → Company
  │     ├── FK → AccountType
  │     └── FK → Parent (self-referential)
  ├── Journal[]
  │     └── code, name, journal_type, sequence_prefix
  └── JournalEntry[]
        ├── FK → Company, Journal, FiscalYear, User, Branch
        ├── status: draft | posted | cancelled
        ├── hash + previous_hash (audit chain)
        └── JournalEntryLine[]
              ├── FK → JournalEntry, Account, Partner
              ├── debit, credit (CHECK: not both > 0)
              └── line_no, description
```

### AccountType Reference

| Code | Name | Normal Balance | Classification |
|------|------|---------------|----------------|
| ASSET | Assets | Debit | Balance Sheet |
| LIABILITY | Liabilities | Credit | Balance Sheet |
| EQUITY | Equity | Credit | Balance Sheet |
| INCOME | Income | Credit | Profit & Loss |
| EXPENSE | Expenses | Debit | Profit & Loss |
| COGS | Cost of Goods Sold | Debit | Profit & Loss |
| CONTRA_REVENUE | Contra Revenue | Debit | Profit & Loss |

### Journal Entry Status Lifecycle

```
   ┌─────────┐     post_entry()     ┌──────────┐
   │  DRAFT  │ ──────────────────── │  POSTED  │
   └─────────┘                      └────┬─────┘
                                         │ cancel()
                                         ▼
                                    ┌───────────┐
                                    │ CANCELLED  │
                                    │ + Reversal │
                                    │   Entry    │
                                    └───────────┘

- Draft: editable, not yet in reports
- Posted: immutable, included in all reports, hash-chained
- Cancelled: creates a reversal entry (swapped debit/credit),
             reversal is auto-posted, original marked cancelled
```

### Hash Chain (Audit Trail)

When an entry is posted, a SHA-256 hash is computed:

```
hash_input = "{entry_number}|{date}|{total_debit}|{total_credit}|{previous_hash}"
entry.hash = sha256(hash_input)
entry.previous_hash = last_posted_entry.hash (or "0" * 64 for first)
```

This creates an immutable chain — tampering with any posted entry breaks the chain.

---

## Complete Application Flow

### 1. Company Onboarding

```
POST /api/create-company/
{
  "company_code": "jewels",
  "company_name": "Jewels Pvt Ltd",
  "admin_username": "admin",
  "admin_password": "securepass",
  "admin_email": "admin@jewels.com",
  "gst_number": "29XXXXX1234Z1",
  "address": "Bangalore, India",
  "phone": "9876543210"
}

Backend performs:
  1. CREATE DATABASE "company_jewels"
  2. INSERT into routes DB: company_code → DB credentials
  3. Run all Django migrations on new database
  4. Create Company record
  5. Create admin User (is_staff=True, is_superuser=True)
  6. Seed: 7 AccountTypes, 50+ Chart of Accounts, 8 Journals, 1 Fiscal Year
```

### 2. Login

```
Step 1: POST /api/auth/verify-company/
        { "company_code": "jewels" }
        → { "valid": true }

Step 2: POST /api/auth/login/
        { "company_code": "jewels", "username": "admin", "password": "securepass" }
        → { "access": "eyJ...", "refresh": "eyJ...",
            "user": { "id": 1, "username": "admin" },
            "company": { "code": "jewels", "name": "Jewels Pvt Ltd" } }
```

### 3. Create a Journal Entry

```
POST /api/journal-entries/
Authorization: Bearer <access_token>
{
  "company": 1,
  "journal": 1,           // e.g. SAL (Sales Journal)
  "date": "2026-02-24",
  "narration": "Gold necklace sale",
  "entry_type": "manual",
  "lines": [
    { "account": 5, "description": "Cash received", "debit": "50000.00", "credit": "0.00" },
    { "account": 22, "description": "Gold sales", "debit": "0.00", "credit": "50000.00" }
  ]
}

Backend validates:
  ✓ Total debit == total credit
  ✓ At least 2 lines
  ✓ No line has both debit and credit > 0
  ✓ Open fiscal year exists for the date
  ✓ Date is not on/before lock date
  ✓ Generates entry number: SAL2025-26/0001

→ Returns entry with status: "draft"
```

### 4. Post the Entry

```
POST /api/journal-entries/{id}/post_entry/

Backend:
  ✓ Validates status is "draft"
  ✓ Computes SHA-256 hash chain
  ✓ Sets status = "posted", posted_at = now()

→ Entry is now immutable and appears in all reports
```

### 5. Cancel a Posted Entry

```
POST /api/journal-entries/{id}/cancel/

Backend:
  1. Validates status is "posted" and not locked
  2. Creates REVERSAL entry (swaps debit ↔ credit on all lines)
  3. Auto-posts the reversal entry
  4. Marks original as "cancelled"
  → Two entries exist: original (cancelled) + reversal (posted)
```

### 6. Generate Reports

All reports only include **posted** entries.

```
GET /api/reports/trial-balance/?company=1&as_of_date=2026-03-31
GET /api/reports/profit-loss/?company=1&from_date=2025-04-01&to_date=2026-03-31
GET /api/reports/balance-sheet/?company=1&as_of_date=2026-03-31
GET /api/reports/general-ledger/?company=1&account_code=1000&from_date=2025-04-01&to_date=2026-03-31
GET /api/reports/day-book/?company=1&date=2026-02-24
GET /api/reports/account-balances/?company=1
```

---

## API Endpoints

### Authentication (Public — no JWT required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/verify-company/` | Check if company code exists |
| POST | `/api/auth/login/` | Login with company context, returns JWT |
| POST | `/api/auth/logout/` | Logout (client discards tokens) |
| POST | `/api/auth/create-company/` | Create company with full provisioning |
| POST | `/api/auth/token/` | Obtain JWT token pair |
| POST | `/api/auth/token/refresh/` | Refresh access token |

### Foundation CRUD (JWT required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/companies/` | List / Create companies |
| GET/PUT/DELETE | `/api/companies/{id}/` | Retrieve / Update / Delete |
| GET/POST | `/api/branches/` | List / Create branches |
| GET/PUT/DELETE | `/api/branches/{id}/` | Retrieve / Update / Delete |
| GET/POST | `/api/users/` | List / Create users |
| GET/PUT/DELETE | `/api/users/{id}/` | Retrieve / Update / Delete |
| GET/POST | `/api/parties/` | List / Create parties (customer/supplier) |
| GET/PUT/DELETE | `/api/parties/{id}/` | Retrieve / Update / Delete |

### Accounting CRUD (JWT required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/api/fiscal-years/` | List / Create fiscal years |
| POST | `/api/fiscal-years/{id}/close/` | Close a fiscal year |
| GET | `/api/account-types/` | List account types (read-only) |
| GET/POST | `/api/chart-of-accounts/` | List / Create accounts |
| GET | `/api/chart-of-accounts/tree/` | Hierarchical tree view |
| GET/POST | `/api/journals/` | List / Create journals |
| GET/POST | `/api/journal-entries/` | List / Create entries |
| GET | `/api/journal-entries/{id}/` | Entry detail with lines |
| POST | `/api/journal-entries/{id}/post_entry/` | Post a draft entry |
| POST | `/api/journal-entries/{id}/cancel/` | Cancel a posted entry |

### Reports (JWT required)

| Method | Endpoint | Params | Description |
|--------|----------|--------|-------------|
| GET | `/api/reports/trial-balance/` | company, as_of_date | Trial balance as of date |
| GET | `/api/reports/profit-loss/` | company, from_date, to_date | Income statement |
| GET | `/api/reports/balance-sheet/` | company, as_of_date | A = L + E |
| GET | `/api/reports/general-ledger/` | company, account_code, from_date, to_date | Account transactions with running balance |
| GET | `/api/reports/day-book/` | company, date | All entries for a date |
| GET | `/api/reports/account-balances/` | company | Current balance per account |

---

## Frontend Pages & Routing

| Route | Page Component | Description |
|-------|---------------|-------------|
| `/login` | Login.tsx | Two-step login (company verify → credentials) |
| `/` | Dashboard.tsx | Account balances overview |
| `/chart-of-accounts` | ChartOfAccounts.tsx | Hierarchical account tree (read-only) |
| `/journal-entries` | JournalEntries.tsx | List with search & status filter |
| `/journal-entries/new` | JournalEntryCreate.tsx | Create entry with line items |
| `/journal-entries/:id` | JournalEntryDetail.tsx | View entry, post or cancel |
| `/reports/trial-balance` | TrialBalance.tsx | Trial balance report |
| `/reports/profit-loss` | ProfitLoss.tsx | Profit & Loss statement |
| `/reports/balance-sheet` | BalanceSheet.tsx | Balance Sheet report |
| `/reports/general-ledger` | GeneralLedger.tsx | Per-account ledger with running balance |
| `/reports/day-book` | DayBook.tsx | All entries for a specific date |

### Layout Structure

```
┌─────────────────────────────────────────────┐
│ Topbar (company name, user info, logout)    │
├────────────┬────────────────────────────────┤
│            │                                │
│  Sidebar   │       Page Content             │
│            │                                │
│  Dashboard │   (routes render here)         │
│  CoA       │                                │
│  Entries   │                                │
│  ────────  │                                │
│  Reports   │                                │
│   TB       │                                │
│   P&L      │                                │
│   BS       │                                │
│   GL       │                                │
│   DayBook  │                                │
│            │                                │
└────────────┴────────────────────────────────┘
```

---

## Reports

### Trial Balance
- Aggregates all posted entries up to `as_of_date`
- Groups by account, calculates debit/credit balances based on normal balance direction
- Shows grand totals and whether the trial balance is balanced

### Profit & Loss
- Filters by date range (`from_date` to `to_date`)
- Includes: INCOME, EXPENSE, COGS, CONTRA_REVENUE account types
- Calculates: Total Income, Total COGS, Gross Profit, Total Expenses, Net Profit

### Balance Sheet
- As of a specific date
- Includes: ASSET, LIABILITY, EQUITY account types
- Injects current year earnings from P&L into Equity section
- Validates: Assets = Liabilities + Equity

### General Ledger
- Per-account detail view for a date range
- Shows: Opening balance, each transaction with running balance, closing balance
- Includes: journal name, entry number, narration, partner

### Day Book
- All posted entries for a specific date
- Each entry shows its lines with account, description, debit, credit
- Shows entry totals per entry and day totals

### Account Balances
- Current balance for all active accounts
- Calculated based on normal balance direction

---

## Seed Data (Indian Chart of Accounts)

### Account Types (7)
ASSET, LIABILITY, EQUITY, INCOME, EXPENSE, COGS, CONTRA_REVENUE

### Journals (8)

| Code | Name | Type | Prefix |
|------|------|------|--------|
| SAL | Sales Journal | sale | SAL |
| SRT | Sales Return Journal | sale_return | SRT |
| PUR | Purchase Journal | purchase | PUR |
| BNK | Bank Journal | bank | BNK |
| CSH | Cash Journal | cash | CSH |
| EXP | Expense Journal | expense | EXP |
| GEN | General Journal | general | GEN |
| OPN | Opening Balance Journal | opening | OPN |

### Chart of Accounts (50+ accounts, Indian structure)

**Assets (1xxx)**
- 1000 Cash, 1010 Bank Account
- 1100 Accounts Receivable, 1200 Inventory (Gold, Silver, Diamond, Other)
- 1300 Customer Advances
- 1400–1420 GST Input (CGST, SGST, IGST)

**Liabilities (2xxx)**
- 2100 Accounts Payable, 2200–2220 GST Payable (CGST, SGST, IGST)
- 2300 Customer Advances (Liability), 2400 Sundry Creditors

**Equity (3xxx)**
- 3000 Capital Account, 3100 Retained Earnings

**Revenue (4xxx)**
- 4000–4030 Sales (Gold, Silver, Diamond, Other Jewellery)
- 4100 Making Charges Income, 4200 Stone Value Income, 4900 Other Income

**Contra Revenue (4xxx)**
- 4500 Sales Returns

**COGS (5xxx)**
- 5000 Cost of Gold, 5010 Cost of Silver, 5020 Cost of Old Metal/Exchange

**Expenses (6xxx)**
- 6000 Salaries, 6010 Rent, 6020 Utilities, 6030 Making Charges Expense
- 6040 Hallmarking Charges, 6050 Miscellaneous, 6060 Round Off

### Fiscal Year
- Auto-generated based on Indian FY: April 1 → March 31
- Example: Created in Feb 2026 → FY "2025-26" (Apr 2025 – Mar 2026)

---

## Audit & Issues Report

### Backend: CLEAN

The backend is well-structured with proper separation of concerns. All models, serializers, views, and services are properly interconnected. No hardcoded values — all configuration comes from environment variables.

| Area | Status |
|------|--------|
| Multi-tenancy | Fully implemented (DB-per-tenant) |
| Authentication | Complete JWT flow with custom claims |
| Database routing | Correct (router + middleware + thread-local) |
| Business logic | Proper service layer with validation |
| Serializer-model match | All matched correctly |
| CRUD coverage | All models have full CRUD |
| Report services | All 6 reports implemented |

### Frontend: Issues Found

#### CRITICAL: Hardcoded `company: 1` in 9 pages

Every API call that needs a company parameter uses hardcoded `company: 1` instead of pulling from `AuthContext`. The auth context properly stores company info after login, but no page uses it.

**Affected pages:**
- `Dashboard.tsx:43` — `params: { company: 1 }`
- `ChartOfAccounts.tsx:103` — `params: { company: 1 }`
- `JournalEntries.tsx:50` — `company: "1"`
- `JournalEntryCreate.tsx:67,70,140` — `company: 1` (3 occurrences)
- `reports/TrialBalance.tsx:46` — `company: 1`
- `reports/ProfitLoss.tsx:92` — `company: 1`
- `reports/BalanceSheet.tsx:97` — `company: 1`
- `reports/GeneralLedger.tsx:71,82` — `company: 1`
- `reports/DayBook.tsx:63` — `company: 1`

**Impact:** Works for first company only. Breaks multi-tenancy on the frontend. Should use `useAuth()` to get dynamic company ID.

#### BUG: Day Book missing day totals from backend

The frontend `DayBook.tsx` expects `day_total_debit` and `day_total_credit` in the API response (lines 35-36), but the backend `ReportService.day_book()` only returns `total_entries` (count). The day total debit/credit fields are never computed or sent.

**Backend returns:**
```python
{ "date": "...", "entries": [...], "total_entries": 5 }
```

**Frontend expects:**
```typescript
{ date: string, entries: [...], day_total_debit: number, day_total_credit: number }
```

**Result:** Day totals show as ₹0.00 or NaN.

#### Other Frontend Gaps

| Issue | Severity | Details |
|-------|----------|---------|
| No pagination UI | Medium | Backend paginates (50/page) but no next/prev buttons |
| No account CRUD UI | Low | CoA page is read-only, no create/edit/delete |
| No party management page | Low | Backend has full CRUD but no frontend page |
| No fiscal year management page | Low | Backend has CRUD + close action, no frontend page |
| Global `lineKeyCounter` variable | Low | `JournalEntryCreate.tsx:49` — module-level mutable, fragile |

---

## Tech Stack

### Backend
- **Python 3.12** + **Django 5** + **Django REST Framework**
- **PostgreSQL** (multi-database)
- **SimpleJWT** for authentication
- **django-filter** for query filtering
- **django-cors-headers** for CORS

### Frontend
- **React 19** + **TypeScript 5.9**
- **Vite 7** (build tool)
- **Tailwind CSS 4** (styling)
- **shadcn/ui** + **Radix UI** (component library)
- **React Router 7** (routing)
- **TanStack React Query** (data fetching, available but not heavily used yet)
- **Axios** (HTTP client with JWT interceptor)
- **Lucide React** (icons)

### Infrastructure
- 3 PostgreSQL databases minimum: `default`, `routes`, `company_xxx` per tenant
- Vite dev server proxies `/api` → Django at `localhost:8000`
- Environment variables for all secrets and configuration
