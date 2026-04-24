import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Bell,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  Key,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Newspaper,
  Plug,
  Send,
  Settings,
  Sparkles,
  Sun,
  TrendingUp,
  User,
  X,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { api } from "@/lib/api";
import { Logo } from "./Logo";
import { Button } from "./ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";
import { Disclaimer } from "./Disclaimer";
import { cn } from "@/lib/utils";

const NAV = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/portfolio", icon: Briefcase, label: "Portfolio" },
  { to: "/news", icon: Newspaper, label: "News" },
  { to: "/ipos", icon: TrendingUp, label: "IPOs" },
  { to: "/alerts", icon: Bell, label: "Alerts" },
];

const SETTINGS_NAV = [
  { to: "/settings/brokers", icon: Plug, label: "Brokers" },
  { to: "/settings/notifications", icon: Settings, label: "Notifications" },
  { to: "/settings/telegram", icon: Send, label: "Telegram" },
  { to: "/settings/api-keys", icon: Key, label: "API keys" },
  { to: "/settings/help", icon: HelpCircle, label: "Broker help" },
];

export function AppShell() {
  const { user, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: unread } = useQuery({
    queryKey: ["alerts-unread"],
    queryFn: async () => (await api.get<{ count: number }>("/api/alerts/unread-count")).data.count,
    refetchInterval: 60_000,
    enabled: !!user,
  });

  useEffect(() => setMobileOpen(false), [navigate]);

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex flex-col border-r border-border bg-card transition-all duration-200",
          collapsed ? "w-16" : "w-60",
          mobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-border px-3">
          <NavLink to="/" className="flex items-center gap-2">
            <Logo size={28} />
            {!collapsed && <span className="font-bold tracking-tight">MarketMitra</span>}
          </NavLink>
          <Button
            variant="ghost"
            size="icon"
            className="hidden h-7 w-7 md:inline-flex"
            onClick={() => setCollapsed((c) => !c)}
            aria-label="Toggle sidebar"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </Button>
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileOpen(false)}
            aria-label="Close menu"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-2">
          <SidebarSection title="Main" collapsed={collapsed} items={NAV} unread={unread} />
          <div className="my-3 border-t border-border" />
          <SidebarSection title="Settings" collapsed={collapsed} items={SETTINGS_NAV} />
        </nav>

        <div className="border-t border-border p-2">
          <NavItem to="/profile" icon={User} label="Profile" collapsed={collapsed} />
        </div>
      </aside>

      <div className={cn("flex min-h-screen flex-1 flex-col transition-all duration-200", collapsed ? "md:pl-16" : "md:pl-60")}>
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-background/80 px-4 backdrop-blur">
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </Button>

          <div className="flex flex-1 items-center justify-end gap-2">
            <Button variant="ghost" size="icon" onClick={toggle} aria-label="Toggle theme">
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
            <Button variant="ghost" size="icon" asChild aria-label="Alerts">
              <NavLink to="/alerts" className="relative">
                <Bell className="h-4 w-4" />
                {unread ? (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-destructive px-1 text-[10px] font-bold text-destructive-foreground">
                    {unread > 99 ? "99+" : unread}
                  </span>
                ) : null}
              </NavLink>
            </Button>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" size="sm" className="gap-2">
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                    {(user?.full_name ?? user?.email ?? "?")[0]?.toUpperCase()}
                  </span>
                  <span className="hidden text-sm sm:inline">{user?.full_name ?? user?.email}</span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <div className="px-2 py-1.5 text-xs text-muted-foreground">{user?.email}</div>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={() => navigate("/profile")}>
                  <User className="h-4 w-4" />
                  Profile
                </DropdownMenuItem>
                <DropdownMenuItem onClick={() => navigate("/settings/notifications")}>
                  <Settings className="h-4 w-4" />
                  Settings
                </DropdownMenuItem>
                <DropdownMenuSeparator />
                <DropdownMenuItem onClick={logout} className="text-destructive">
                  <LogOut className="h-4 w-4" />
                  Sign out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>

        <main className="flex-1 px-4 py-6 md:px-8 md:py-8">
          <Outlet />
        </main>

        <footer className="border-t border-border bg-card/40 py-4">
          <Disclaimer />
        </footer>
      </div>

      {mobileOpen && (
        <button
          type="button"
          aria-label="Close sidebar overlay"
          className="fixed inset-0 z-30 bg-black/50 backdrop-blur-sm md:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}
    </div>
  );
}

function SidebarSection({
  title,
  items,
  collapsed,
  unread,
}: {
  title: string;
  items: { to: string; icon: typeof Sparkles; label: string }[];
  collapsed: boolean;
  unread?: number;
}) {
  return (
    <div className="space-y-0.5">
      {!collapsed && (
        <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          {title}
        </div>
      )}
      {items.map((it) => (
        <NavItem key={it.to} {...it} collapsed={collapsed} badge={it.to === "/alerts" ? unread : undefined} />
      ))}
    </div>
  );
}

function NavItem({
  to,
  icon: Icon,
  label,
  collapsed,
  badge,
}: {
  to: string;
  icon: typeof Sparkles;
  label: string;
  collapsed: boolean;
  badge?: number;
}) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-3 rounded-md px-2 py-2 text-sm font-medium transition-colors",
          isActive ? "bg-accent text-accent-foreground" : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
        )
      }
    >
      <Icon className="h-4 w-4 shrink-0" />
      {!collapsed && <span className="flex-1 truncate">{label}</span>}
      {!collapsed && badge ? (
        <span className="rounded-full bg-destructive px-1.5 text-[10px] font-bold text-destructive-foreground">
          {badge > 99 ? "99+" : badge}
        </span>
      ) : null}
    </NavLink>
  );
}
