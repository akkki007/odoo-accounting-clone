import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ChevronRight, ChevronDown, RefreshCw } from "lucide-react";
import { cn } from "@/lib/utils";

interface COANode {
  id: number;
  code: string;
  name: string;
  account_type_name: string;
  account_type_code: string;
  is_system: boolean;
  is_active: boolean;
  children: COANode[];
}

function AccountRow({
  node,
  depth = 0,
}: {
  node: COANode;
  depth?: number;
}) {
  const [expanded, setExpanded] = useState(depth < 1);
  const hasChildren = node.children.length > 0;

  const typeColors: Record<string, string> = {
    ASSET: "bg-blue-100 text-blue-800",
    LIABILITY: "bg-red-100 text-red-800",
    EQUITY: "bg-purple-100 text-purple-800",
    INCOME: "bg-green-100 text-green-800",
    EXPENSE: "bg-orange-100 text-orange-800",
    COGS: "bg-amber-100 text-amber-800",
    CONTRA_REVENUE: "bg-pink-100 text-pink-800",
  };

  return (
    <>
      <tr className="border-b border-border hover:bg-muted/50 transition-colors">
        <td className="py-2 px-3">
          <div
            className="flex items-center gap-1"
            style={{ paddingLeft: `${depth * 20}px` }}
          >
            {hasChildren ? (
              <button
                onClick={() => setExpanded(!expanded)}
                className="p-0.5 hover:bg-muted rounded"
              >
                {expanded ? (
                  <ChevronDown className="h-4 w-4" />
                ) : (
                  <ChevronRight className="h-4 w-4" />
                )}
              </button>
            ) : (
              <span className="w-5" />
            )}
            <span className="font-mono text-sm">{node.code}</span>
          </div>
        </td>
        <td className="py-2 px-3">
          <span className={cn("text-sm", hasChildren && "font-medium")}>
            {node.name}
          </span>
        </td>
        <td className="py-2 px-3">
          <Badge
            variant="secondary"
            className={cn(
              "text-xs",
              typeColors[node.account_type_code] || ""
            )}
          >
            {node.account_type_name}
          </Badge>
        </td>
        <td className="py-2 px-3 text-center">
          {node.is_system && (
            <Badge variant="outline" className="text-xs">
              System
            </Badge>
          )}
        </td>
      </tr>
      {expanded &&
        node.children.map((child) => (
          <AccountRow key={child.id} node={child} depth={depth + 1} />
        ))}
    </>
  );
}

export default function ChartOfAccounts() {
  const [tree, setTree] = useState<COANode[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchTree = () => {
    setLoading(true);
    api
      .get("/chart-of-accounts/tree/", { params: { company: 1 } })
      .then((res) => setTree(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchTree();
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Chart of Accounts</h1>
          <p className="text-muted-foreground">
            Hierarchical view of all ledger accounts
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={fetchTree}>
          <RefreshCw className="h-4 w-4 mr-1" />
          Refresh
        </Button>
      </div>

      <div className="border rounded-lg overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b">
              <th className="text-left py-2 px-3 text-sm font-medium w-40">
                Code
              </th>
              <th className="text-left py-2 px-3 text-sm font-medium">
                Name
              </th>
              <th className="text-left py-2 px-3 text-sm font-medium w-40">
                Type
              </th>
              <th className="text-center py-2 px-3 text-sm font-medium w-24">
                Flags
              </th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={4} className="py-8 text-center text-muted-foreground">
                  Loading...
                </td>
              </tr>
            ) : tree.length === 0 ? (
              <tr>
                <td colSpan={4} className="py-8 text-center text-muted-foreground">
                  No accounts found. Run seed command first.
                </td>
              </tr>
            ) : (
              tree.map((node) => <AccountRow key={node.id} node={node} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
