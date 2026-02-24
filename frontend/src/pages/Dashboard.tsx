import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import api from "@/lib/api";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Wallet,
  ArrowDownRight,
  ArrowUpRight,
  FileText,
  Scale,
  TrendingUp,
  BookOpen,
} from "lucide-react";

interface AccountBalance {
  code: string;
  name: string;
  balance: number;
}

const fmt = (n: number) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(n);

export default function Dashboard() {
  const { company } = useAuth();
  const [balances, setBalances] = useState<AccountBalance[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!company) return;
    api
      .get("/reports/account-balances/", { params: { company: 1 } })
      .then((res) => setBalances(res.data.accounts))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [company]);

  const getBalance = (code: string) =>
    balances.find((b) => b.code === code)?.balance ?? 0;

  const cash = getBalance("1100");
  const receivables = getBalance("1300");
  const payables = getBalance("2100");

  const summaryCards = [
    {
      title: "Cash in Hand",
      value: fmt(cash),
      icon: Wallet,
      color: "text-green-600",
    },
    {
      title: "Receivables",
      value: fmt(receivables),
      icon: ArrowDownRight,
      color: "text-blue-600",
    },
    {
      title: "Payables",
      value: fmt(payables),
      icon: ArrowUpRight,
      color: "text-red-600",
    },
  ];

  const quickLinks = [
    {
      title: "New Journal Entry",
      href: "/journal-entries/new",
      icon: FileText,
    },
    { title: "Trial Balance", href: "/reports/trial-balance", icon: Scale },
    { title: "Profit & Loss", href: "/reports/profit-loss", icon: TrendingUp },
    { title: "Chart of Accounts", href: "/chart-of-accounts", icon: BookOpen },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-muted-foreground">
          Welcome back. Here's your financial overview.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {summaryCards.map((card) => (
          <Card key={card.title}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {card.title}
              </CardTitle>
              <card.icon className={`h-5 w-5 ${card.color}`} />
            </CardHeader>
            <CardContent>
              {loading ? (
                <div className="h-8 w-32 bg-muted animate-pulse rounded" />
              ) : (
                <p className="text-2xl font-bold">{card.value}</p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <div>
        <h2 className="text-lg font-semibold mb-3">Quick Actions</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {quickLinks.map((link) => (
            <Link key={link.href} to={link.href}>
              <Card className="hover:bg-accent transition-colors cursor-pointer">
                <CardContent className="flex items-center gap-3 p-4">
                  <link.icon className="h-5 w-5 text-muted-foreground" />
                  <span className="text-sm font-medium">{link.title}</span>
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
