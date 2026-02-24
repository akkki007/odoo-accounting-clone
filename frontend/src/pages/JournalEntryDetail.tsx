import { useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { ArrowLeft, Send, XCircle } from "lucide-react";

interface EntryLine {
  id: number;
  line_no: number;
  account_code: string;
  account_name: string;
  partner_name: string | null;
  description: string;
  debit: string;
  credit: string;
}

interface JournalEntryData {
  id: number;
  entry_number: string;
  date: string;
  journal_name: string;
  journal_code: string;
  fiscal_year_name: string | null;
  status: string;
  entry_type: string;
  narration: string;
  total_debit: string;
  total_credit: string;
  is_locked: boolean;
  hash: string | null;
  user_name: string | null;
  created_at: string;
  posted_at: string | null;
  cancelled_at: string | null;
  lines: EntryLine[];
}

const statusColors: Record<string, string> = {
  draft: "bg-yellow-100 text-yellow-800",
  posted: "bg-green-100 text-green-800",
  cancelled: "bg-red-100 text-red-800",
};

const fmt = (n: string | number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
  }).format(Number(n));

export default function JournalEntryDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [entry, setEntry] = useState<JournalEntryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchEntry = () => {
    setLoading(true);
    api
      .get(`/journal-entries/${id}/`)
      .then((res) => setEntry(res.data))
      .catch(() => setError("Failed to load entry"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchEntry();
  }, [id]);

  const handlePost = async () => {
    setActionLoading(true);
    setError("");
    try {
      await api.post(`/journal-entries/${id}/post_entry/`);
      fetchEntry();
    } catch (err: unknown) {
      const msg =
        err && typeof err === "object" && "response" in err
          ? (err as { response?: { data?: { error?: string } } }).response?.data?.error
          : undefined;
      setError(msg || "Failed to post entry");
    } finally {
      setActionLoading(false);
    }
  };

  const handleCancel = async () => {
    setActionLoading(true);
    setError("");
    try {
      await api.post(`/journal-entries/${id}/cancel/`);
      fetchEntry();
    } catch (err: unknown) {
      const msg =
        err && typeof err === "object" && "response" in err
          ? (err as { response?: { data?: { error?: string } } }).response?.data?.error
          : undefined;
      setError(msg || "Failed to cancel entry");
    } finally {
      setActionLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="py-8 text-center text-muted-foreground">Loading...</div>
    );
  }

  if (!entry) {
    return (
      <div className="py-8 text-center text-muted-foreground">
        Entry not found.
      </div>
    );
  }

  return (
    <div className="space-y-4 max-w-5xl">
      <div className="flex items-center gap-3">
        <Button variant="ghost" size="sm" onClick={() => navigate("/journal-entries")}>
          <ArrowLeft className="h-4 w-4" />
        </Button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold">{entry.entry_number}</h1>
          <p className="text-muted-foreground text-sm">
            {entry.journal_name} &middot; {entry.date}
          </p>
        </div>
        <Badge variant="secondary" className={`text-sm ${statusColors[entry.status]}`}>
          {entry.status.toUpperCase()}
        </Badge>
      </div>

      {error && (
        <div className="bg-destructive/10 text-destructive text-sm p-3 rounded-md">
          {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Entry Details</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div>
              <p className="text-muted-foreground">Journal</p>
              <p className="font-medium">{entry.journal_name}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Date</p>
              <p className="font-medium">{entry.date}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Fiscal Year</p>
              <p className="font-medium">{entry.fiscal_year_name || "-"}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Entry Type</p>
              <p className="font-medium capitalize">{entry.entry_type}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Created By</p>
              <p className="font-medium">{entry.user_name || "-"}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Created At</p>
              <p className="font-medium">
                {new Date(entry.created_at).toLocaleString("en-IN")}
              </p>
            </div>
            {entry.posted_at && (
              <div>
                <p className="text-muted-foreground">Posted At</p>
                <p className="font-medium">
                  {new Date(entry.posted_at).toLocaleString("en-IN")}
                </p>
              </div>
            )}
            {entry.hash && (
              <div>
                <p className="text-muted-foreground">Hash</p>
                <p className="font-mono text-xs">{entry.hash.slice(0, 16)}...</p>
              </div>
            )}
          </div>
          {entry.narration && (
            <div className="mt-4">
              <p className="text-muted-foreground text-sm">Narration</p>
              <p className="text-sm mt-1">{entry.narration}</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Lines</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-muted/50 border-b">
                  <th className="text-left py-2 px-3 text-sm font-medium w-10">
                    #
                  </th>
                  <th className="text-left py-2 px-3 text-sm font-medium">
                    Account
                  </th>
                  <th className="text-left py-2 px-3 text-sm font-medium">
                    Description
                  </th>
                  <th className="text-left py-2 px-3 text-sm font-medium">
                    Partner
                  </th>
                  <th className="text-right py-2 px-3 text-sm font-medium w-36">
                    Debit
                  </th>
                  <th className="text-right py-2 px-3 text-sm font-medium w-36">
                    Credit
                  </th>
                </tr>
              </thead>
              <tbody>
                {entry.lines.map((line) => (
                  <tr key={line.id} className="border-b">
                    <td className="py-2 px-3 text-sm text-muted-foreground">
                      {line.line_no}
                    </td>
                    <td className="py-2 px-3 text-sm">
                      <span className="font-mono">{line.account_code}</span>{" "}
                      {line.account_name}
                    </td>
                    <td className="py-2 px-3 text-sm text-muted-foreground">
                      {line.description || "-"}
                    </td>
                    <td className="py-2 px-3 text-sm text-muted-foreground">
                      {line.partner_name || "-"}
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {Number(line.debit) > 0 ? fmt(line.debit) : ""}
                    </td>
                    <td className="py-2 px-3 text-sm text-right font-mono">
                      {Number(line.credit) > 0 ? fmt(line.credit) : ""}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="bg-muted/30 font-medium">
                  <td colSpan={4} className="py-2 px-3 text-sm text-right">
                    Total:
                  </td>
                  <td className="py-2 px-3 text-sm text-right font-mono">
                    {fmt(entry.total_debit)}
                  </td>
                  <td className="py-2 px-3 text-sm text-right font-mono">
                    {fmt(entry.total_credit)}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </CardContent>
      </Card>

      <div className="flex gap-3 justify-end">
        {entry.status === "draft" && (
          <Button onClick={handlePost} disabled={actionLoading}>
            <Send className="h-4 w-4 mr-1" />
            {actionLoading ? "Posting..." : "Post Entry"}
          </Button>
        )}
        {entry.status === "posted" && !entry.is_locked && (
          <Dialog>
            <DialogTrigger asChild>
              <Button variant="destructive" disabled={actionLoading}>
                <XCircle className="h-4 w-4 mr-1" />
                Cancel Entry
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Cancel Journal Entry?</DialogTitle>
                <DialogDescription>
                  This will create a reversal entry with swapped debits and
                  credits. The original entry will be marked as cancelled.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <Button variant="destructive" onClick={handleCancel} disabled={actionLoading}>
                  {actionLoading ? "Cancelling..." : "Confirm Cancel"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        )}
      </div>
    </div>
  );
}
