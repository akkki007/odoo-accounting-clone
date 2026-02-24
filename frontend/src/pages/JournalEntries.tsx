import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Plus, Eye } from "lucide-react";

interface JournalEntryRow {
  id: number;
  entry_number: string;
  date: string;
  journal_name: string;
  journal_code: string;
  status: string;
  entry_type: string;
  narration: string;
  total_debit: string;
  total_credit: string;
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

export default function JournalEntries() {
  const [entries, setEntries] = useState<JournalEntryRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("all");
  const [search, setSearch] = useState("");

  const fetchEntries = () => {
    setLoading(true);
    const params: Record<string, string> = { company: "1" };
    if (statusFilter !== "all") params.status = statusFilter;
    if (search) params.search = search;

    api
      .get("/journal-entries/", { params })
      .then((res) => setEntries(res.data.results))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchEntries();
  }, [statusFilter]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchEntries();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Journal Entries</h1>
          <p className="text-muted-foreground">
            View and manage all journal entries
          </p>
        </div>
        <Link to="/journal-entries/new">
          <Button>
            <Plus className="h-4 w-4 mr-1" />
            New Entry
          </Button>
        </Link>
      </div>

      <div className="flex gap-3">
        <form onSubmit={handleSearch} className="flex gap-2 flex-1">
          <Input
            placeholder="Search by entry number or narration..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="max-w-sm"
          />
          <Button type="submit" variant="secondary">
            Search
          </Button>
        </form>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Statuses</SelectItem>
            <SelectItem value="draft">Draft</SelectItem>
            <SelectItem value="posted">Posted</SelectItem>
            <SelectItem value="cancelled">Cancelled</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="border rounded-lg overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b">
              <th className="text-left py-2.5 px-3 text-sm font-medium">
                Entry #
              </th>
              <th className="text-left py-2.5 px-3 text-sm font-medium">
                Date
              </th>
              <th className="text-left py-2.5 px-3 text-sm font-medium">
                Journal
              </th>
              <th className="text-left py-2.5 px-3 text-sm font-medium">
                Narration
              </th>
              <th className="text-right py-2.5 px-3 text-sm font-medium">
                Amount
              </th>
              <th className="text-center py-2.5 px-3 text-sm font-medium">
                Status
              </th>
              <th className="text-center py-2.5 px-3 text-sm font-medium w-20">
                Action
              </th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-muted-foreground">
                  Loading...
                </td>
              </tr>
            ) : entries.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-muted-foreground">
                  No journal entries found.
                </td>
              </tr>
            ) : (
              entries.map((entry) => (
                <tr
                  key={entry.id}
                  className="border-b hover:bg-muted/50 transition-colors"
                >
                  <td className="py-2.5 px-3 font-mono text-sm">
                    {entry.entry_number}
                  </td>
                  <td className="py-2.5 px-3 text-sm">{entry.date}</td>
                  <td className="py-2.5 px-3 text-sm">{entry.journal_name}</td>
                  <td className="py-2.5 px-3 text-sm text-muted-foreground truncate max-w-[200px]">
                    {entry.narration || "-"}
                  </td>
                  <td className="py-2.5 px-3 text-sm text-right font-mono">
                    {fmt(entry.total_debit)}
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <Badge
                      variant="secondary"
                      className={statusColors[entry.status] || ""}
                    >
                      {entry.status}
                    </Badge>
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <Link to={`/journal-entries/${entry.id}`}>
                      <Button variant="ghost" size="sm">
                        <Eye className="h-4 w-4" />
                      </Button>
                    </Link>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
