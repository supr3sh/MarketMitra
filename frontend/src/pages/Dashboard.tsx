import { useQuery } from "@tanstack/react-query";
import {
  AreaChart,
  Area,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { ArrowDownRight, ArrowUpRight, Briefcase, IndianRupee, TrendingUp } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { fmtINR, fmtPct } from "@/lib/format";
import { Link } from "react-router-dom";

type AnalysisRes = {
  summary: {
    total_value: number;
    invested: number;
    pnl: number;
    pnl_pct: number;
    concentration_top1_pct: number;
    concentration_top3_pct: number;
  };
  sector_breakdown: Record<string, number>;
  holdings: Array<{
    ticker: string;
    sector: string;
    value: number;
    pnl: number;
    pnl_pct: number;
    ltp: number;
  }>;
};

type Alert = {
  id: string;
  title: string;
  body: string;
  severity: "red" | "amber" | "green" | "blue";
  alert_type: string;
  created_at: string;
};

type Ipo = {
  id: string;
  symbol: string;
  name: string;
  open_date: string | null;
  score: number | null;
  rationale: string | null;
};

export default function DashboardPage() {
  const { data: analysis, isLoading } = useQuery({
    queryKey: ["portfolio-analysis"],
    queryFn: async () => (await api.get<AnalysisRes>("/api/portfolio/analysis")).data,
  });

  const { data: alerts } = useQuery({
    queryKey: ["alerts-recent"],
    queryFn: async () => (await api.get<Alert[]>("/api/alerts?limit=5")).data,
  });

  const { data: ipos } = useQuery({
    queryKey: ["ipos-upcoming"],
    queryFn: async () => (await api.get<Ipo[]>("/api/ipos?status=upcoming")).data,
  });

  const summary = analysis?.summary;
  const movers = (analysis?.holdings ?? []).slice().sort((a, b) => Math.abs(b.pnl_pct) - Math.abs(a.pnl_pct)).slice(0, 5);

  // Simple "value over time" placeholder using the holdings list. If we had a
  // historic snapshot table we'd query that here; for now we generate a
  // smooth line based on current value so the area chart isn't empty.
  const chartData = Array.from({ length: 14 }).map((_, i) => ({
    day: `D${i + 1}`,
    value: summary ? Math.round(summary.invested + (summary.pnl * (i + 1)) / 14) : 0,
  }));

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-sm text-muted-foreground">Snapshot of your portfolio, alerts and the market.</p>
        </div>
      </header>

      <div className="grid gap-4 md:grid-cols-3">
        <Kpi
          label="Portfolio value"
          value={isLoading ? null : fmtINR(summary?.total_value ?? 0)}
          subtitle={`Invested ${fmtINR(summary?.invested ?? 0)}`}
          icon={<IndianRupee className="h-4 w-4" />}
        />
        <Kpi
          label="P&L"
          value={isLoading ? null : fmtINR(summary?.pnl ?? 0)}
          subtitle={isLoading ? null : fmtPct(summary?.pnl_pct ?? 0)}
          tone={summary && summary.pnl >= 0 ? "bull" : "bear"}
          icon={summary && summary.pnl >= 0 ? <ArrowUpRight className="h-4 w-4" /> : <ArrowDownRight className="h-4 w-4" />}
        />
        <Kpi
          label="Top concentration"
          value={isLoading ? null : `${(summary?.concentration_top1_pct ?? 0).toFixed(1)}%`}
          subtitle={`Top-3: ${(summary?.concentration_top3_pct ?? 0).toFixed(1)}%`}
          icon={<Briefcase className="h-4 w-4" />}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Portfolio value (14d projection)</CardTitle>
        </CardHeader>
        <CardContent className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="hsl(var(--primary))" stopOpacity={0.45} />
                  <stop offset="100%" stopColor="hsl(var(--primary))" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="hsl(var(--border))" strokeDasharray="3 3" />
              <XAxis dataKey="day" tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} />
              <YAxis tick={{ fontSize: 11, fill: "hsl(var(--muted-foreground))" }} />
              <Tooltip
                contentStyle={{ background: "hsl(var(--popover))", border: "1px solid hsl(var(--border))", borderRadius: 8 }}
                formatter={(v: number) => [fmtINR(v), "Value"]}
              />
              <Area type="monotone" dataKey="value" stroke="hsl(var(--primary))" fill="url(#g)" />
            </AreaChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              Top movers
              <Link to="/portfolio" className="text-xs font-normal text-primary hover:underline">View all</Link>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {movers.length === 0 && <EmptyHint message="Add holdings to see your movers." cta="Add a stock" to="/portfolio" />}
            {movers.map((h) => (
              <div key={h.ticker} className="flex items-center justify-between rounded-md border border-border/60 p-3">
                <div>
                  <div className="font-mono text-sm font-semibold">{h.ticker}</div>
                  <div className="text-xs text-muted-foreground">{h.sector}</div>
                </div>
                <div className="text-right">
                  <div className="num text-sm">{fmtINR(h.ltp)}</div>
                  <div className={`text-xs font-medium ${h.pnl_pct >= 0 ? "text-bull" : "text-bear"}`}>{fmtPct(h.pnl_pct)}</div>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              Recent alerts
              <Link to="/alerts" className="text-xs font-normal text-primary hover:underline">View all</Link>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {(!alerts || alerts.length === 0) && <EmptyHint message="No alerts yet — we'll notify you of important moves." />}
            {alerts?.map((a) => (
              <div key={a.id} className="flex items-start gap-3 rounded-md border border-border/60 p-3">
                <Badge variant={a.severity === "red" ? "destructive" : a.severity === "amber" ? "warn" : a.severity === "green" ? "bull" : "secondary"}>
                  {a.alert_type.replace("_", " ")}
                </Badge>
                <div className="flex-1">
                  <div className="text-sm font-medium">{a.title}</div>
                  <div className="line-clamp-2 text-xs text-muted-foreground">{a.body}</div>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            Upcoming IPOs
            <Link to="/ipos" className="text-xs font-normal text-primary hover:underline">View all</Link>
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-3">
          {(!ipos || ipos.length === 0) && (
            <div className="md:col-span-3"><EmptyHint message="No upcoming IPOs cached. We refresh twice a day." /></div>
          )}
          {ipos?.slice(0, 3).map((i) => (
            <div key={i.id} className="rounded-md border border-border/60 p-3">
              <div className="flex items-center justify-between">
                <div className="font-mono text-sm font-semibold">{i.symbol}</div>
                <Badge variant={(i.score ?? 0) >= 75 ? "bull" : "warn"}>
                  <TrendingUp className="mr-1 h-3 w-3" /> {Math.round(i.score ?? 0)}/100
                </Badge>
              </div>
              <div className="mt-1 line-clamp-1 text-sm">{i.name}</div>
              <div className="mt-1 text-xs text-muted-foreground">Opens {i.open_date ?? "TBD"}</div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

function Kpi({
  label,
  value,
  subtitle,
  icon,
  tone,
}: {
  label: string;
  value: string | null;
  subtitle?: string | null;
  icon?: React.ReactNode;
  tone?: "bull" | "bear";
}) {
  return (
    <Card>
      <CardContent className="pt-5">
        <div className="flex items-center justify-between">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">{label}</p>
          <div className="text-muted-foreground">{icon}</div>
        </div>
        {value === null ? (
          <Skeleton className="mt-2 h-7 w-32" />
        ) : (
          <p className={`mt-2 text-2xl font-bold ${tone === "bull" ? "text-bull" : tone === "bear" ? "text-bear" : ""}`}>{value}</p>
        )}
        {subtitle && <p className="mt-1 text-xs text-muted-foreground">{subtitle}</p>}
      </CardContent>
    </Card>
  );
}

function EmptyHint({ message, cta, to }: { message: string; cta?: string; to?: string }) {
  return (
    <div className="rounded-md border border-dashed border-border/70 p-6 text-center">
      <p className="text-sm text-muted-foreground">{message}</p>
      {cta && to && (
        <Link to={to} className="mt-2 inline-block text-sm font-medium text-primary hover:underline">
          {cta} →
        </Link>
      )}
    </div>
  );
}
