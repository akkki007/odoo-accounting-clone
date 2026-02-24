import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { RefreshCw } from "lucide-react";

interface BSItem {
  code: string;
  name: string;
  balance: number;
}

interface BSData {
  as_of_date: string;
  assets: BSItem[];
  total_assets: number;
  liabilities: BSItem[];
  total_liabilities: number;
  equity: BSItem[];
  current_year_earnings: number;
  total_equity: number;
  total_liabilities_and_equity: number;
  is_balanced: boolean;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(n);

function BSSection({
  title,
  items,
  total,
  extraRow,
}: {
  title: string;
  items: BSItem[];
  total: number;
  extraRow?: { label: string; amount: number };
}) {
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
                {fmt(item.balance)}
              </td>
            </tr>
          ))}
          {extraRow && (
            <tr className="border-b border-border/50 italic">
              <td className="py-1.5 text-sm text-muted-foreground pl-4">
                {extraRow.label}
              </td>
              <td className="py-1.5 text-sm text-right font-mono w-40">
                {fmt(extraRow.amount)}
              </td>
            </tr>
          )}
          <tr className="font-medium">
            <td className="py-2 text-sm">Total {title}</td>
            <td className="py-2 text-sm text-right font-mono w-40">
              {fmt(total)}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}

export default function BalanceSheet() {
  const [asOfDate, setAsOfDate] = useState(
    new Date().toISOString().split("T")[0]
  );
  const [data, setData] = useState<BSData | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchReport = () => {
    setLoading(true);
    api
      .get("/reports/balance-sheet/", {
        params: { company: 1, as_of_date: asOfDate },
      })
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Balance Sheet</h1>
        <p className="text-muted-foreground">
          Assets = Liabilities + Equity as of a date
        </p>
      </div>

      <div className="flex items-end gap-3">
        <div className="space-y-2">
          <Label>As of Date</Label>
          <Input type="date" value={asOfDate} onChange={(e) => setAsOfDate(e.target.value)} className="w-48" />
        </div>
        <Button onClick={fetchReport} disabled={loading}>
          <RefreshCw className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`} />
          Generate
        </Button>
      </div>

      {data && (
        <Card className="max-w-2xl">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-lg">
              Balance Sheet as of {data.as_of_date}
            </CardTitle>
            <Badge variant={data.is_balanced ? "default" : "destructive"}>
              {data.is_balanced ? "Balanced" : "NOT Balanced"}
            </Badge>
          </CardHeader>
          <CardContent className="space-y-4">
            <BSSection
              title="Assets"
              items={data.assets}
              total={data.total_assets}
            />

            <Separator />

            <BSSection
              title="Liabilities"
              items={data.liabilities}
              total={data.total_liabilities}
            />

            <Separator />

            <BSSection
              title="Equity"
              items={data.equity}
              total={data.total_equity}
              extraRow={
                data.current_year_earnings !== 0
                  ? {
                      label: "Current Year Earnings",
                      amount: data.current_year_earnings,
                    }
                  : undefined
              }
            />

            <Separator />

            <div className="flex justify-between font-bold text-base py-2">
              <span>Total Liabilities + Equity</span>
              <span className="font-mono">
                {fmt(data.total_liabilities_and_equity)}
              </span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
