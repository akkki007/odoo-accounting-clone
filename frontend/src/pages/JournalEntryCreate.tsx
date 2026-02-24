import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Plus, Trash2, Save, Send } from "lucide-react";

interface JournalOption {
  id: number;
  code: string;
  name: string;
}

interface AccountOption {
  id: number;
  code: string;
  name: string;
}

interface LineItem {
  key: number;
  account_id: string;
  description: string;
  debit: string;
  credit: string;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(n);

let lineKeyCounter = 2;

export default function JournalEntryCreate() {
  const navigate = useNavigate();
  const [journals, setJournals] = useState<JournalOption[]>([]);
  const [accounts, setAccounts] = useState<AccountOption[]>([]);
  const [journalId, setJournalId] = useState("");
  const [date, setDate] = useState(new Date().toISOString().split("T")[0]);
  const [narration, setNarration] = useState("");
  const [lines, setLines] = useState<LineItem[]>([
    { key: 0, account_id: "", description: "", debit: "", credit: "" },
    { key: 1, account_id: "", description: "", debit: "", credit: "" },
  ]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .get("/journals/", { params: { company: 1, page_size: 100 } })
      .then((res) => setJournals(res.data.results));
    api
      .get("/chart-of-accounts/", { params: { company: 1, is_active: true, page_size: 200 } })
      .then((res) => setAccounts(res.data.results));
  }, []);

  const addLine = () => {
    setLines([
      ...lines,
      {
        key: lineKeyCounter++,
        account_id: "",
        description: "",
        debit: "",
        credit: "",
      },
    ]);
  };

  const removeLine = (key: number) => {
    if (lines.length <= 2) return;
    setLines(lines.filter((l) => l.key !== key));
  };

  const updateLine = (key: number, field: keyof LineItem, value: string) => {
    setLines(
      lines.map((l) => {
        if (l.key !== key) return l;
        const updated = { ...l, [field]: value };
        // If entering debit, clear credit and vice versa
        if (field === "debit" && value) updated.credit = "";
        if (field === "credit" && value) updated.debit = "";
        return updated;
      })
    );
  };

  const totalDebit = lines.reduce((s, l) => s + (parseFloat(l.debit) || 0), 0);
  const totalCredit = lines.reduce(
    (s, l) => s + (parseFloat(l.credit) || 0),
    0
  );
  const difference = totalDebit - totalCredit;
  const isBalanced = Math.abs(difference) < 0.01;

  const handleSubmit = async (postAfter: boolean) => {
    setError("");

    if (!journalId) {
      setError("Please select a journal");
      return;
    }
    if (!date) {
      setError("Please select a date");
      return;
    }
    if (!isBalanced) {
      setError("Entry must be balanced (total debit = total credit)");
      return;
    }

    const validLines = lines.filter(
      (l) => l.account_id && (parseFloat(l.debit) > 0 || parseFloat(l.credit) > 0)
    );
    if (validLines.length < 2) {
      setError("At least 2 lines with amounts are required");
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        company: 1,
        journal: parseInt(journalId),
        date,
        narration,
        entry_type: "manual",
        lines: validLines.map((l) => ({
          account: parseInt(l.account_id),
          description: l.description,
          debit: l.debit || "0.00",
          credit: l.credit || "0.00",
        })),
      };

      const res = await api.post("/journal-entries/", payload);
      const entryId = res.data.id;

      if (postAfter) {
        await api.post(`/journal-entries/${entryId}/post_entry/`);
      }

      navigate(`/journal-entries/${entryId}`);
    } catch (err: unknown) {
      const msg =
        err && typeof err === "object" && "response" in err
          ? (err as { response?: { data?: { error?: string } } }).response?.data?.error
          : undefined;
      setError(msg || "Failed to create entry. Check your data.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-4 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold">New Journal Entry</h1>
        <p className="text-muted-foreground">
          Create a manual double-entry journal entry
        </p>
      </div>

      {error && (
        <div className="bg-destructive/10 text-destructive text-sm p-3 rounded-md">
          {error}
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Entry Header</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="space-y-2">
              <Label>Journal *</Label>
              <Select value={journalId} onValueChange={setJournalId}>
                <SelectTrigger>
                  <SelectValue placeholder="Select journal" />
                </SelectTrigger>
                <SelectContent>
                  {journals.map((j) => (
                    <SelectItem key={j.id} value={String(j.id)}>
                      {j.code} - {j.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Date *</Label>
              <Input
                type="date"
                value={date}
                onChange={(e) => setDate(e.target.value)}
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label>Narration</Label>
            <Textarea
              placeholder="Description of this journal entry..."
              value={narration}
              onChange={(e) => setNarration(e.target.value)}
              rows={2}
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg">Entry Lines</CardTitle>
          <Button variant="outline" size="sm" onClick={addLine}>
            <Plus className="h-4 w-4 mr-1" />
            Add Line
          </Button>
        </CardHeader>
        <CardContent>
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-muted/50 border-b">
                  <th className="text-left py-2 px-3 text-sm font-medium w-60">
                    Account
                  </th>
                  <th className="text-left py-2 px-3 text-sm font-medium">
                    Description
                  </th>
                  <th className="text-right py-2 px-3 text-sm font-medium w-36">
                    Debit
                  </th>
                  <th className="text-right py-2 px-3 text-sm font-medium w-36">
                    Credit
                  </th>
                  <th className="w-12" />
                </tr>
              </thead>
              <tbody>
                {lines.map((line) => (
                  <tr key={line.key} className="border-b">
                    <td className="py-1.5 px-2">
                      <Select
                        value={line.account_id}
                        onValueChange={(v) =>
                          updateLine(line.key, "account_id", v)
                        }
                      >
                        <SelectTrigger className="h-9 text-sm">
                          <SelectValue placeholder="Select account" />
                        </SelectTrigger>
                        <SelectContent>
                          {accounts.map((a) => (
                            <SelectItem key={a.id} value={String(a.id)}>
                              {a.code} - {a.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </td>
                    <td className="py-1.5 px-2">
                      <Input
                        className="h-9 text-sm"
                        placeholder="Description"
                        value={line.description}
                        onChange={(e) =>
                          updateLine(line.key, "description", e.target.value)
                        }
                      />
                    </td>
                    <td className="py-1.5 px-2">
                      <Input
                        className="h-9 text-sm text-right font-mono"
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="0.00"
                        value={line.debit}
                        onChange={(e) =>
                          updateLine(line.key, "debit", e.target.value)
                        }
                      />
                    </td>
                    <td className="py-1.5 px-2">
                      <Input
                        className="h-9 text-sm text-right font-mono"
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="0.00"
                        value={line.credit}
                        onChange={(e) =>
                          updateLine(line.key, "credit", e.target.value)
                        }
                      />
                    </td>
                    <td className="py-1.5 px-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => removeLine(line.key)}
                        disabled={lines.length <= 2}
                      >
                        <Trash2 className="h-4 w-4 text-muted-foreground" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="bg-muted/30 font-medium">
                  <td colSpan={2} className="py-2 px-3 text-sm text-right">
                    Totals:
                  </td>
                  <td className="py-2 px-3 text-sm text-right font-mono">
                    {fmt(totalDebit)}
                  </td>
                  <td className="py-2 px-3 text-sm text-right font-mono">
                    {fmt(totalCredit)}
                  </td>
                  <td />
                </tr>
                <tr>
                  <td colSpan={2} className="py-2 px-3 text-sm text-right">
                    Difference:
                  </td>
                  <td
                    colSpan={2}
                    className={`py-2 px-3 text-sm text-right font-mono font-bold ${
                      isBalanced ? "text-green-600" : "text-red-600"
                    }`}
                  >
                    {fmt(Math.abs(difference))}
                    {!isBalanced && (
                      <span className="ml-1 text-xs font-normal">
                        ({difference > 0 ? "Dr" : "Cr"} excess)
                      </span>
                    )}
                    {isBalanced && " (Balanced)"}
                  </td>
                  <td />
                </tr>
              </tfoot>
            </table>
          </div>

          <div className="flex justify-end gap-3 mt-4">
            <Button
              variant="outline"
              onClick={() => navigate("/journal-entries")}
            >
              Cancel
            </Button>
            <Button
              variant="secondary"
              disabled={submitting || !isBalanced}
              onClick={() => handleSubmit(false)}
            >
              <Save className="h-4 w-4 mr-1" />
              Save as Draft
            </Button>
            <Button
              disabled={submitting || !isBalanced}
              onClick={() => handleSubmit(true)}
            >
              <Send className="h-4 w-4 mr-1" />
              Save & Post
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
