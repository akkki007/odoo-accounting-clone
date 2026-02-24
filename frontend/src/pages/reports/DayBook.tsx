import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { RefreshCw } from "lucide-react";

interface DayBookLine {
  line_no: number;
  account_code: string;
  account_name: string;
  partner: string | null;
  description: string;
  debit: number;
  credit: number;
}

interface DayBookEntry {
  id: number;
  entry_number: string;
  journal: string;
  date: string;
  narration: string;
  status: string;
  total_debit: number;
  total_credit: number;
  lines: DayBookLine[];
}

interface DayBookData {
  date: string;
  entries: DayBookEntry[];
  day_total_debit: number;
  day_total_credit: number;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(n);

const statusColor: Record<string, string> = {
  draft: "bg-yellow-100 text-yellow-800",
  posted: "bg-green-100 text-green-800",
  cancelled: "bg-red-100 text-red-800",
};

export default function DayBook() {
  const today = new Date().toISOString().split("T")[0];

  const [date, setDate] = useState(today);
  const [data, setData] = useState<DayBookData | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchReport = () => {
    setLoading(true);
    api
      .get("/reports/day-book/", {
        params: { company: 1, date },
      })
      .then((res) => setData(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold">Day Book</h1>
        <p className="text-muted-foreground">
          All journal entries for a specific date
        </p>
      </div>

      <div className="flex items-end gap-3">
        <div className="space-y-2">
          <Label>Date</Label>
          <Input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="w-48"
          />
        </div>
        <Button onClick={fetchReport} disabled={loading}>
          <RefreshCw className={`h-4 w-4 mr-1 ${loading ? "animate-spin" : ""}`} />
          Generate
        </Button>
      </div>

      {data && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Showing {data.entries.length} entries for {data.date}
          </p>

          {data.entries.length === 0 ? (
            <Card>
              <CardContent className="py-8 text-center text-muted-foreground">
                No journal entries found for this date.
              </CardContent>
            </Card>
          ) : (
            <>
              {data.entries.map((entry) => (
                <Card key={entry.id}>
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-base font-mono">
                        {entry.entry_number}
                      </CardTitle>
                      <Badge className={statusColor[entry.status] || ""} variant="outline">
                        {entry.status}
                      </Badge>
                    </div>
                    <div className="flex gap-4 text-sm text-muted-foreground">
                      <span>Journal: {entry.journal}</span>
                      {entry.narration && <span>— {entry.narration}</span>}
                    </div>
                  </CardHeader>
                  <CardContent>
                    <div className="border rounded-lg overflow-hidden">
                      <table className="w-full">
                        <thead>
                          <tr className="bg-muted/50 border-b">
                            <th className="text-left py-2 px-3 text-sm font-medium w-10">#</th>
                            <th className="text-left py-2 px-3 text-sm font-medium w-24">Account</th>
                            <th className="text-left py-2 px-3 text-sm font-medium">Description</th>
                            <th className="text-right py-2 px-3 text-sm font-medium w-32">Debit</th>
                            <th className="text-right py-2 px-3 text-sm font-medium w-32">Credit</th>
                          </tr>
                        </thead>
                        <tbody>
                          {entry.lines.map((line) => (
                            <tr key={line.line_no} className="border-b hover:bg-muted/30">
                              <td className="py-2 px-3 text-sm text-muted-foreground">
                                {line.line_no}
                              </td>
                              <td className="py-2 px-3 text-sm font-mono">
                                {line.account_code}
                              </td>
                              <td className="py-2 px-3 text-sm">
                                <span className="font-medium">{line.account_name}</span>
                                {line.description && (
                                  <span className="text-muted-foreground ml-1">
                                    — {line.description}
                                  </span>
                                )}
                                {line.partner && (
                                  <span className="text-xs text-muted-foreground ml-1">
                                    ({line.partner})
                                  </span>
                                )}
                              </td>
                              <td className="py-2 px-3 text-sm text-right font-mono">
                                {line.debit > 0 ? fmt(line.debit) : "-"}
                              </td>
                              <td className="py-2 px-3 text-sm text-right font-mono">
                                {line.credit > 0 ? fmt(line.credit) : "-"}
                              </td>
                            </tr>
                          ))}
                          <tr className="bg-muted/20 font-bold">
                            <td colSpan={3} className="py-2 px-3 text-sm text-right">
                              Entry Total:
                            </td>
                            <td className="py-2 px-3 text-sm text-right font-mono">
                              {fmt(entry.total_debit)}
                            </td>
                            <td className="py-2 px-3 text-sm text-right font-mono">
                              {fmt(entry.total_credit)}
                            </td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              ))}

              <Card>
                <CardContent className="py-4">
                  <div className="flex justify-end gap-8 text-sm font-bold">
                    <span>Day Total:</span>
                    <span className="font-mono w-32 text-right">
                      {fmt(data.day_total_debit)}
                    </span>
                    <span className="font-mono w-32 text-right">
                      {fmt(data.day_total_credit)}
                    </span>
                  </div>
                </CardContent>
              </Card>
            </>
          )}
        </div>
      )}
    </div>
  );
}
