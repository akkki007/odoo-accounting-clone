import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RefreshCw } from "lucide-react";

interface AccountOption {
  id: number;
  code: string;
  name: string;
}

interface GLTransaction {
  date: string;
  entry_number: string;
  journal: string;
  narration: string;
  description: string;
  partner: string | null;
  debit: number;
  credit: number;
  balance: number;
}

interface GLData {
  account_code: string;
  account_name: string;
  normal_balance: string;
  from_date: string;
  to_date: string;
  opening_balance: number;
  transactions: GLTransaction[];
  closing_balance: number;
  total_debit: number;
  total_credit: number;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(n);

export default function GeneralLedger() {
  const today = new Date();
  const fyStart =
    today.getMonth() >= 3
      ? `${today.getFullYear()}-04-01`
      : `${today.getFullYear() - 1}-04-01`;

  const [accounts, setAccounts] = useState<AccountOption[]>([]);
  const [accountCode, setAccountCode] = useState("");
  const [fromDate, setFromDate] = useState(fyStart);
  const [toDate, setToDate] = useState(today.toISOString().split("T")[0]);
  const [data, setData] = useState<GLData | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api
      .get("/chart-of-accounts/", {
        params: { company: 1, is_active: true, page_size: 200 },
      })
      .then((res) => setAccounts(res.data.results));
  }, []);

  const fetchReport = () => {
    if (!accountCode) return;
    setLoading(true);
    api
      .get("/reports/general-ledger/", {
        params: {
          company: 1,
          account_code: accountCode,
          from_date: fromDate,
          to_date: toDate,
        },
      })
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">General Ledger</h1>
        <p className="text-muted-foreground">
          Transaction history for a specific account
        </p>
      </div>

      <div className="flex items-end gap-3 flex-wrap">
        <div className="space-y-2 w-72">
          <Label>Account</Label>
          <Select value={accountCode} onValueChange={setAccountCode}>
            <SelectTrigger>
              <SelectValue placeholder="Select account" />
            </SelectTrigger>
            <SelectContent>
              {accounts.map((a) => (
                <SelectItem key={a.id} value={a.code}>
                  {a.code} - {a.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-2">
          <Label>From</Label>
          <Input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className="w-48" />
        </div>
        <div className="space-y-2">
          <Label>To</Label>
          <Input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className="w-48" />
        </div>
        <Button onClick={fetchReport} disabled={loading || !accountCode}>
          <RefreshCw className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`} />
          Generate
        </Button>
      </div>

      {data && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">
              {data.account_code} - {data.account_name}
            </CardTitle>
            <p className="text-sm text-muted-foreground">
              {data.from_date} to {data.to_date} &middot; Normal balance:{" "}
              {data.normal_balance}
            </p>
          </CardHeader>
          <CardContent>
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full">
                <thead>
                  <tr className="bg-muted/50 border-b">
                    <th className="text-left py-2 px-3 text-sm font-medium w-28">Date</th>
                    <th className="text-left py-2 px-3 text-sm font-medium w-40">Entry #</th>
                    <th className="text-left py-2 px-3 text-sm font-medium">Description</th>
                    <th className="text-right py-2 px-3 text-sm font-medium w-32">Debit</th>
                    <th className="text-right py-2 px-3 text-sm font-medium w-32">Credit</th>
                    <th className="text-right py-2 px-3 text-sm font-medium w-36">Balance</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="border-b bg-muted/20 font-medium">
                    <td colSpan={5} className="py-2 px-3 text-sm">
                      Opening Balance
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {fmt(data.opening_balance)}
                    </td>
                  </tr>
                  {data.transactions.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-6 text-center text-muted-foreground">
                        No transactions in this period.
                      </td>
                    </tr>
                  ) : (
                    data.transactions.map((t, i) => (
                      <tr key={i} className="border-b hover:bg-muted/30">
                        <td className="py-2 px-3 text-sm">{t.date}</td>
                        <td className="py-2 px-3 text-sm font-mono">{t.entry_number}</td>
                        <td className="py-2 px-3 text-sm text-muted-foreground">
                          {t.description || t.narration}
                          {t.partner && (
                            <span className="ml-1 text-xs">({t.partner})</span>
                          )}
                        </td>
                        <td className="py-2 px-3 text-sm text-right font-mono">
                          {t.debit > 0 ? fmt(t.debit) : "-"}
                        </td>
                        <td className="py-2 px-3 text-sm text-right font-mono">
                          {t.credit > 0 ? fmt(t.credit) : "-"}
                        </td>
                        <td className="py-2 px-3 text-sm text-right font-mono font-medium">
                          {fmt(t.balance)}
                        </td>
                      </tr>
                    ))
                  )}
                  <tr className="bg-muted/20 font-bold">
                    <td colSpan={3} className="py-2 px-3 text-sm text-right">
                      Totals / Closing:
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {fmt(data.total_debit)}
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {fmt(data.total_credit)}
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {fmt(data.closing_balance)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
