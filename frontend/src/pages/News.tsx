import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Filter, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { api, apiError } from "@/lib/api";

type NewsItem = {
  id: string;
  title: string;
  summary: string | null;
  url: string;
  source: string;
  published_at: string;
  sentiment_score: number | null;
  sentiment_label: "positive" | "neutral" | "negative" | null;
  tickers: string[];
};

export default function NewsPage() {
  const qc = useQueryClient();
  const [sentiment, setSentiment] = useState<string>("all");
  const [holdingsOnly, setHoldingsOnly] = useState(false);

  const { data, isLoading } = useQuery({
    queryKey: ["news", sentiment, holdingsOnly],
    queryFn: async () => {
      const params: Record<string, string | boolean> = {};
      if (sentiment !== "all") params.sentiment = sentiment;
      if (holdingsOnly) params.holdings_only = true;
      return (await api.get<NewsItem[]>("/api/news", { params })).data;
    },
  });

  const refresh = useMutation({
    mutationFn: async () => api.post("/api/news/refresh"),
    onSuccess: () => {
      toast.success("News refreshed.");
      qc.invalidateQueries({ queryKey: ["news"] });
    },
    onError: (e) => toast.error(apiError(e)),
  });

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">News</h1>
          <p className="text-sm text-muted-foreground">
            Aggregated from Moneycontrol, Economic Times, LiveMint and Business Standard. Sentiment by FinBERT (or fallback).
          </p>
        </div>
        <Button onClick={() => refresh.mutate()} variant="outline" size="sm" disabled={refresh.isPending}>
          <RefreshCw className={`h-4 w-4 ${refresh.isPending ? "animate-spin" : ""}`} /> Refresh
        </Button>
      </header>

      <Card>
        <CardContent className="flex flex-wrap items-center gap-4 py-4">
          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Sentiment</span>
            <Select value={sentiment} onValueChange={setSentiment}>
              <SelectTrigger className="w-32"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All</SelectItem>
                <SelectItem value="positive">Positive</SelectItem>
                <SelectItem value="neutral">Neutral</SelectItem>
                <SelectItem value="negative">Negative</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div className="flex items-center gap-2">
            <Switch id="ho" checked={holdingsOnly} onCheckedChange={setHoldingsOnly} />
            <label htmlFor="ho" className="text-sm">Only my holdings</label>
          </div>
        </CardContent>
      </Card>

      {isLoading && <p className="text-sm text-muted-foreground">Loading...</p>}

      <div className="space-y-3">
        {data?.length === 0 && (
          <Card><CardContent className="py-10 text-center text-sm text-muted-foreground">No news matches your filters.</CardContent></Card>
        )}
        {data?.map((n) => (
          <Card key={n.id}>
            <CardHeader className="pb-2">
              <div className="flex items-start justify-between gap-3">
                <a href={n.url} target="_blank" rel="noreferrer" className="group inline-flex items-start gap-2">
                  <CardTitle className="group-hover:underline">{n.title}</CardTitle>
                  <ExternalLink className="mt-1 h-3.5 w-3.5 text-muted-foreground" />
                </a>
                <Badge variant={n.sentiment_label === "positive" ? "bull" : n.sentiment_label === "negative" ? "bear" : "secondary"}>
                  {n.sentiment_label ?? "neutral"}
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <p className="line-clamp-3 text-sm text-muted-foreground">{n.summary?.replace(/<[^>]+>/g, "")}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                <span>{n.source}</span>
                <span>·</span>
                <span>{new Date(n.published_at).toLocaleString()}</span>
                {n.tickers.length > 0 && (
                  <>
                    <span>·</span>
                    {n.tickers.map((t) => (
                      <Badge key={t} variant="outline" className="font-mono">{t}</Badge>
                    ))}
                  </>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
