import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { api, apiError } from "@/lib/api";
import { fmtINR } from "@/lib/format";

type Ipo = {
  id: string;
  symbol: string;
  name: string;
  issue_size_cr: number | null;
  price_min: number | null;
  price_max: number | null;
  lot_size: number | null;
  open_date: string | null;
  close_date: string | null;
  listing_date: string | null;
  status: string;
  gmp: number | null;
  score: number | null;
  rationale: string | null;
};

export default function IposPage() {
  const qc = useQueryClient();
  const [status, setStatus] = useState("upcoming");
  const { data, isLoading } = useQuery({
    queryKey: ["ipos", status],
    queryFn: async () => (await api.get<Ipo[]>("/api/ipos", { params: { status } })).data,
  });
  const refresh = useMutation({
    mutationFn: async () => api.post("/api/ipos/refresh"),
    onSuccess: () => {
      toast.success("IPO calendar refreshed.");
      qc.invalidateQueries({ queryKey: ["ipos"] });
    },
    onError: (e) => toast.error(apiError(e)),
  });

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">IPOs</h1>
          <p className="text-sm text-muted-foreground">
            Upcoming, open and closed IPOs with a transparent MarketMitra score (0–100).
          </p>
        </div>
        <Button onClick={() => refresh.mutate()} variant="outline" size="sm" disabled={refresh.isPending}>
          <RefreshCw className={`h-4 w-4 ${refresh.isPending ? "animate-spin" : ""}`} /> Refresh
        </Button>
      </header>

      <Tabs value={status} onValueChange={setStatus}>
        <TabsList>
          <TabsTrigger value="upcoming">Upcoming</TabsTrigger>
          <TabsTrigger value="open">Open</TabsTrigger>
          <TabsTrigger value="closed">Closed</TabsTrigger>
        </TabsList>
        <TabsContent value={status} className="mt-4">
          {isLoading && <p className="text-sm text-muted-foreground">Loading...</p>}
          {data?.length === 0 && (
            <Card><CardContent className="py-10 text-center text-sm text-muted-foreground">No IPOs in this bucket. Try refreshing.</CardContent></Card>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            {data?.map((i) => (
              <Card key={i.id}>
                <CardHeader>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <CardTitle className="font-mono">{i.symbol}</CardTitle>
                      <CardDescription>{i.name}</CardDescription>
                    </div>
                    <Badge variant={(i.score ?? 0) >= 75 ? "bull" : (i.score ?? 0) >= 50 ? "warn" : "secondary"}>
                      <Sparkles className="mr-1 h-3 w-3" /> {Math.round(i.score ?? 0)}/100
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-2 text-sm">
                  <div className="grid grid-cols-2 gap-2">
                    <KV label="Open" value={i.open_date ?? "—"} />
                    <KV label="Close" value={i.close_date ?? "—"} />
                    <KV label="Price band" value={i.price_min && i.price_max ? `${fmtINR(i.price_min)} – ${fmtINR(i.price_max)}` : "—"} />
                    <KV label="Lot size" value={i.lot_size ? String(i.lot_size) : "—"} />
                    <KV label="Issue size" value={i.issue_size_cr ? `₹${i.issue_size_cr.toFixed(0)} Cr` : "—"} />
                    <KV label="GMP" value={i.gmp ? fmtINR(i.gmp) : "—"} />
                  </div>
                  {i.rationale && (
                    <p className="rounded-md bg-muted/40 p-2 text-xs text-muted-foreground">
                      {i.rationale}
                    </p>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function KV({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div className="text-[10px] uppercase tracking-wide text-muted-foreground">{label}</div>
      <div className="num text-sm">{value}</div>
    </div>
  );
}
