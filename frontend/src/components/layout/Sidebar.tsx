import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  BookOpen,
  FileText,
  Scale,
  TrendingUp,
  BarChart3,
  BookMarked,
  CalendarDays,
  ChevronDown,
  Library,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useState } from "react";

interface NavItem {
  name: string;
  href: string;
  icon: React.ElementType;
}

interface NavGroup {
  name: string;
  icon: React.ElementType;
  items: NavItem[];
}

const navigation: (NavItem | NavGroup)[] = [
  { name: "Dashboard", href: "/", icon: LayoutDashboard },
  {
    name: "Accounting",
    icon: BookOpen,
    items: [
      { name: "Chart of Accounts", href: "/chart-of-accounts", icon: Library },
      { name: "Journal Entries", href: "/journal-entries", icon: FileText },
    ],
  },
  {
    name: "Reports",
    icon: BarChart3,
    items: [
      { name: "Trial Balance", href: "/reports/trial-balance", icon: Scale },
      { name: "Profit & Loss", href: "/reports/profit-loss", icon: TrendingUp },
      { name: "Balance Sheet", href: "/reports/balance-sheet", icon: BarChart3 },
      {
        name: "General Ledger",
        href: "/reports/general-ledger",
        icon: BookMarked,
      },
      { name: "Day Book", href: "/reports/day-book", icon: CalendarDays },
    ],
  },
];

function isNavGroup(item: NavItem | NavGroup): item is NavGroup {
  return "items" in item;
}

export default function Sidebar() {
  const location = useLocation();
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({
    Accounting: true,
    Reports: true,
  });

  const toggleGroup = (name: string) => {
    setOpenGroups((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  return (
    <aside className="w-64 border-r border-border bg-sidebar text-sidebar-foreground flex flex-col h-screen sticky top-0">
      <div className="p-4 border-b border-sidebar-border">
        <h1 className="text-lg font-bold">Accounting MVP</h1>
      </div>

      <nav className="flex-1 overflow-y-auto p-2 space-y-1">
        {navigation.map((item) => {
          if (isNavGroup(item)) {
            const isOpen = openGroups[item.name] ?? false;
            const isGroupActive = item.items.some(
              (sub) => location.pathname === sub.href
            );

            return (
              <div key={item.name}>
                <button
                  onClick={() => toggleGroup(item.name)}
                  className={cn(
                    "w-full flex items-center gap-2 px-3 py-2 text-sm font-medium rounded-md transition-colors",
                    isGroupActive
                      ? "text-sidebar-primary"
                      : "text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-accent"
                  )}
                >
                  <item.icon className="h-4 w-4" />
                  {item.name}
                  <ChevronDown
                    className={cn(
                      "h-4 w-4 ml-auto transition-transform",
                      isOpen && "rotate-180"
                    )}
                  />
                </button>
                {isOpen && (
                  <div className="ml-4 mt-1 space-y-1">
                    {item.items.map((sub) => (
                      <Link
                        key={sub.href}
                        to={sub.href}
                        className={cn(
                          "flex items-center gap-2 px-3 py-1.5 text-sm rounded-md transition-colors",
                          location.pathname === sub.href
                            ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                            : "text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-accent"
                        )}
                      >
                        <sub.icon className="h-4 w-4" />
                        {sub.name}
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            );
          }

          return (
            <Link
              key={item.href}
              to={item.href}
              className={cn(
                "flex items-center gap-2 px-3 py-2 text-sm rounded-md transition-colors",
                location.pathname === item.href
                  ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                  : "text-sidebar-foreground/70 hover:text-sidebar-foreground hover:bg-sidebar-accent"
              )}
            >
              <item.icon className="h-4 w-4" />
              {item.name}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
