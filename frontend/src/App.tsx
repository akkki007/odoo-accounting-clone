import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "@/contexts/AuthContext";
import AppLayout from "@/components/layout/AppLayout";
import Login from "@/pages/Login";
import Dashboard from "@/pages/Dashboard";
import ChartOfAccounts from "@/pages/ChartOfAccounts";
import JournalEntries from "@/pages/JournalEntries";
import JournalEntryCreate from "@/pages/JournalEntryCreate";
import JournalEntryDetail from "@/pages/JournalEntryDetail";
import TrialBalance from "@/pages/reports/TrialBalance";
import ProfitLoss from "@/pages/reports/ProfitLoss";
import BalanceSheet from "@/pages/reports/BalanceSheet";
import GeneralLedger from "@/pages/reports/GeneralLedger";
import DayBook from "@/pages/reports/DayBook";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<AppLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/chart-of-accounts" element={<ChartOfAccounts />} />
            <Route path="/journal-entries" element={<JournalEntries />} />
            <Route path="/journal-entries/new" element={<JournalEntryCreate />} />
            <Route path="/journal-entries/:id" element={<JournalEntryDetail />} />
            <Route path="/reports/trial-balance" element={<TrialBalance />} />
            <Route path="/reports/profit-loss" element={<ProfitLoss />} />
            <Route path="/reports/balance-sheet" element={<BalanceSheet />} />
            <Route path="/reports/general-ledger" element={<GeneralLedger />} />
            <Route path="/reports/day-book" element={<DayBook />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
