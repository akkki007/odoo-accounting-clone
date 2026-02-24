import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { RefreshCw } from "lucide-react";

interface PLItem {
  code: string;
  name: string;
  amount: number;
}

interface PLData {
  from_date: string;
  to_date: string;
  income: PLItem[];
  total_income: number;
  cogs: PLItem[];
  total_cogs: number;
  gross_profit: number;
  expenses: PLItem[];
  total_expenses: number;
  net_profit: number;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(n);

function SectionTable({
  title,
  items,
  total,
  totalLabel,
}: {
  title: string;
  items: PLItem[];
  total: number;
  totalLabel: string;
}) {
  if (items.length === 0 && total === 0) return null;
  return (
    <div>
      <h3 className="font-semibold text-sm mb-2">{title}</h3>
      <table className="w-full">
        <tbody>
          {items.map((item) => (
            <tr key={item.code} className="border-b border-border/50">
              <td className="py-1.5 text-sm text-muted-foreground pl-4">
                <span className="font-mono mr-2">{item.code}</span>
                {item.name}
              </td>
              <td className="py-1.5 text-sm text-right font-mono w-40">
                {fmt(item.amount)}
              </td>
            </tr>
          ))}
          <tr className="font-medium">
            <td className="py-2 text-sm">{totalLabel}</td>
            <td className="py-2 text-sm text-right font-mono w-40">
              {fmt(total)}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

export default function ProfitLoss() {
  const today = new Date();
  const fyStart =
    today.getMonth() >= 3
      ? `${today.getFullYear()}-04-01`
      : `${today.getFullYear() - 1}-04-01`;

  const [fromDate, setFromDate] = useState(fyStart);
  const [toDate, setToDate] = useState(today.toISOString().split("T")[0]);
  const [data, setData] = useState<PLData | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchReport = () => {
    setLoading(true);
    api
      .get("/reports/profit-loss/", {
        params: { company: 1, from_date: fromDate, to_date: toDate },
      })
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Profit & Loss Statement</h1>
        <p className="text-muted-foreground">
          Income and expenses for a period
        </p>
      </div>

      <div className="flex items-end gap-3">
        <div className="space-y-2">
          <Label>From</Label>
          <Input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} className="w-48" />
        </div>
        <div className="space-y-2">
          <Label>To</Label>
          <Input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} className="w-48" />
        </div>
        <Button onClick={fetchReport} disabled={loading}>
          <RefreshCw className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`} />
          Generate
        </Button>
      </div>

      {data && (
        <Card className="max-w-2xl">
          <CardHeader>
            <CardTitle className="text-lg">
              Profit & Loss: {data.from_date} to {data.to_date}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <SectionTable
              title="Revenue"
              items={data.income}
              total={data.total_income}
              totalLabel="Total Revenue"
            />

            {data.cogs.length > 0 && (
              <>
                <Separator />
                <SectionTable
                  title="Cost of Goods Sold"
                  items={data.cogs}
                  total={data.total_cogs}
                  totalLabel="Total COGS"
                />
                <div className="flex justify-between font-bold text-sm py-2 border-t border-b">
                  <span>Gross Profit</span>
                  <span className="font-mono">{fmt(data.gross_profit)}</span>
                </div>
              </>
            )}

            {data.expenses.length > 0 && (
              <>
                <Separator />
                <SectionTable
                  title="Expenses"
                  items={data.expenses}
                  total={data.total_expenses}
                  totalLabel="Total Expenses"
                />
              </>
            )}

            <Separator />
            <div
              className={`flex justify-between font-bold text-lg py-3 ${
                data.net_profit >= 0 ? "text-green-700" : "text-red-700"
              }`}
            >
              <span>{data.net_profit >= 0 ? "Net Profit" : "Net Loss"}</span>
              <span className="font-mono">{fmt(Math.abs(data.net_profit))}</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
