import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RefreshCw } from "lucide-react";

interface TBAccount {
  code: string;
  name: string;
  account_type: string;
  debit_balance: number;
  credit_balance: number;
}

interface TBData {
  as_of_date: string;
  accounts: TBAccount[];
  total_debits: number;
  total_credits: number;
  is_balanced: boolean;
}

const fmt = (n: number) =>
  n === 0
    ? "-"
    : new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2,
      }).format(n);

export default function TrialBalance() {
  const [asOfDate, setAsOfDate] = useState(
    new Date().toISOString().split("T")[0]
  );
  const [data, setData] = useState<TBData | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchReport = () => {
    setLoading(true);
    api
      .get("/reports/trial-balance/", {
        params: { company: 1, as_of_date: asOfDate },
      })
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Trial Balance</h1>
        <p className="text-muted-foreground">
          Summary of all account balances as of a date
        </p>
      </div>

      <div className="flex items-end gap-3">
        <div className="space-y-2">
          <Label>As of Date</Label>
          <Input
            type="date"
            value={asOfDate}
            onChange={(e) => setAsOfDate(e.target.value)}
            className="w-48"
          />
        </div>
        <Button onClick={fetchReport} disabled={loading}>
          <RefreshCw className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`} />
          Generate
        </Button>
      </div>

      {data && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">
              Trial Balance as of {data.as_of_date}
            </CardTitle>
            <Badge variant={data.is_balanced ? "default" : "destructive"}>
              {data.is_balanced ? "Balanced" : "NOT Balanced"}
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="border rounded-lg overflow-hidden">
              <table className="w-full">
                <thead>
                  <tr className="bg-muted/50 border-b">
                    <th className="text-left py-2.5 px-3 text-sm font-medium w-24">Code</th>
                    <th className="text-left py-2.5 px-3 text-sm font-medium">Account Name</th>
                    <th className="text-left py-2.5 px-3 text-sm font-medium w-28">Type</th>
                    <th className="text-right py-2.5 px-3 text-sm font-medium w-40">Debit</th>
                    <th className="text-right py-2.5 px-3 text-sm font-medium w-40">Credit</th>
                  </tr>
                </thead>
                <tbody>
                  {data.accounts.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-6 text-center text-muted-foreground">
                        No posted entries found for this date.
                      </td>
                    </tr>
                  ) : (
                    data.accounts.map((acc) => (
                      <tr key={acc.code} className="border-b hover:bg-muted/30">
                        <td className="py-2 px-3 font-mono text-sm">{acc.code}</td>
                        <td className="py-2 px-3 text-sm">{acc.name}</td>
                        <td className="py-2 px-3 text-sm text-muted-foreground">{acc.account_type}</td>
                        <td className="py-2 px-3 text-sm text-right font-mono">
                          {fmt(acc.debit_balance)}
                        </td>
                        <td className="py-2 px-3 text-sm text-right font-mono">
                          {fmt(acc.credit_balance)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
                {data.accounts.length > 0 && (
                  <tfoot>
                    <tr className="bg-muted/30 font-bold">
                      <td colSpan={3} className="py-2.5 px-3 text-sm text-right">
                        Totals:
                      </td>
                      <td className="py-2.5 px-3 text-sm text-right font-mono">
                        {fmt(data.total_debits)}
                      </td>
                      <td className="py-2.5 px-3 text-sm text-right font-mono">
                        {fmt(data.total_credits)}
                      </td>
                    </tr>
                  </tfoot>
                )}
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
