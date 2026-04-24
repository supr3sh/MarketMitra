import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCheck } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api, apiError } from "@/lib/api";

type Alert = {
  id: string;
  alert_type: string;
  severity: "red" | "amber" | "green" | "blue";
  title: string;
  body: string;
  tickers: string[];
  is_read: boolean;
  created_at: string;
  channels_sent: string[];
};

export default function AlertsPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["alerts"],
    queryFn: async () => (await api.get<Alert[]>("/api/alerts")).data,
  });
  const markRead = useMutation({
    mutationFn: async (id: string) => api.post(`/api/alerts/${id}/read`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts"] }),
  });
  const markAll = useMutation({
    mutationFn: async () => api.post("/api/alerts/read-all"),
    onSuccess: () => {
      toast.success("All alerts marked as read.");
      qc.invalidateQueries({ queryKey: ["alerts"] });
      qc.invalidateQueries({ queryKey: ["alerts-unread"] });
    },
    onError: (e) => toast.error(apiError(e)),
  });

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Alerts</h1>
          <p className="text-sm text-muted-foreground">Price moves, news impact, IPOs and risk warnings.</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => markAll.mutate()} disabled={markAll.isPending}>
          <CheckCheck className="h-4 w-4" /> Mark all read
        </Button>
      </header>

      {isLoading && <p className="text-sm text-muted-foreground">Loading...</p>}
      {data?.length === 0 && (
        <Card><CardContent className="py-10 text-center text-sm text-muted-foreground">You're all caught up.</CardContent></Card>
      )}

      <div className="space-y-2">
        {data?.map((a) => (
          <Card key={a.id} className={a.is_read ? "opacity-60" : ""}>
            <CardContent className="flex items-start justify-between gap-4 py-4">
              <div className="flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={a.severity === "red" ? "destructive" : a.severity === "amber" ? "warn" : a.severity === "green" ? "bull" : "secondary"}>
                    {a.alert_type.replace("_", " ")}
                  </Badge>
                  {a.tickers.map((t) => (
                    <Badge key={t} variant="outline" className="font-mono">{t}</Badge>
                  ))}
                </div>
                <h3 className="mt-2 text-sm font-semibold">{a.title}</h3>
                <p className="mt-1 whitespace-pre-line text-sm text-muted-foreground">{a.body}</p>
                <p className="mt-1 text-[11px] text-muted-foreground">
                  {new Date(a.created_at).toLocaleString()} · sent via {a.channels_sent.join(", ") || "—"}
                </p>
              </div>
              {!a.is_read && (
                <Button variant="ghost" size="sm" onClick={() => markRead.mutate(a.id)}>
                  Mark read
                </Button>
              )}
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
