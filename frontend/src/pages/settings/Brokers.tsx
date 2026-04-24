import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { AlertTriangle, Plug, RefreshCw, Unplug } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { api, apiError } from "@/lib/api";

type Broker = {
  name: string;
  display_name: string;
  auth_type: "oauth" | "token_paste";
  warnings: string[];
  status: "connected" | "not_connected" | "error";
  last_sync_at: string | null;
  last_sync_error: string | null;
  deployed_public_ip: string | null;
};

export default function BrokersPage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({
    queryKey: ["brokers"],
    queryFn: async () => (await api.get<Broker[]>("/api/brokers")).data,
  });

  const sync = useMutation({
    mutationFn: async (name: string) => api.post(`/api/brokers/${name}/sync`),
    onSuccess: (_, name) => {
      toast.success(`${name} synced.`);
      qc.invalidateQueries({ queryKey: ["brokers"] });
      qc.invalidateQueries({ queryKey: ["portfolio-analysis"] });
    },
    onError: (e) => toast.error(apiError(e)),
  });

  const disconnect = useMutation({
    mutationFn: async (name: string) => api.delete(`/api/brokers/${name}`),
    onSuccess: () => {
      toast.success("Disconnected.");
      qc.invalidateQueries({ queryKey: ["brokers"] });
    },
  });

  const startOAuth = async (name: string) => {
    try {
      const { data: r } = await api.get<{ authorize_url: string }>(`/api/brokers/${name}/oauth/start`);
      window.location.href = r.authorize_url;
    } catch (e) {
      toast.error(apiError(e));
    }
  };

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Brokers</h1>
          <p className="text-sm text-muted-foreground">
            Connect your broker to auto-sync holdings.
            <Link to="/settings/help" className="ml-2 text-primary hover:underline">
              Setup help →
            </Link>
          </p>
        </div>
      </header>

      {isLoading && <p className="text-sm text-muted-foreground">Loading...</p>}

      <div className="grid gap-4 md:grid-cols-2">
        {data?.map((b) => (
          <Card key={b.name}>
            <CardHeader>
              <div className="flex items-start justify-between">
                <div>
                  <CardTitle>{b.display_name}</CardTitle>
                  <CardDescription>{b.auth_type === "oauth" ? "OAuth login" : "Paste API token"}</CardDescription>
                </div>
                <Badge variant={b.status === "connected" ? "bull" : b.status === "error" ? "destructive" : "secondary"}>
                  {b.status.replace("_", " ")}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              {b.warnings.length > 0 && (
                <div className="rounded-md border border-warn/40 bg-warn/10 p-3 text-xs text-foreground">
                  <div className="mb-1 flex items-center gap-1 font-medium text-warn">
                    <AlertTriangle className="h-3.5 w-3.5" /> Notes
                  </div>
                  <ul className="list-disc space-y-0.5 pl-4">
                    {b.warnings.map((w, idx) => (
                      <li key={idx}>{w}</li>
                    ))}
                  </ul>
                  {b.deployed_public_ip && (
                    <p className="mt-2">Whitelist this IP: <code className="font-mono">{b.deployed_public_ip}</code></p>
                  )}
                </div>
              )}

              {b.last_sync_at && (
                <p className="text-xs text-muted-foreground">Last sync: {new Date(b.last_sync_at).toLocaleString()}</p>
              )}
              {b.last_sync_error && (
                <p className="text-xs text-destructive">{b.last_sync_error}</p>
              )}

              <div className="flex flex-wrap gap-2">
                {b.status !== "connected" && b.auth_type === "oauth" && (
                  <Button onClick={() => startOAuth(b.name)}><Plug className="h-4 w-4" /> Connect</Button>
                )}
                {b.status !== "connected" && b.auth_type === "token_paste" && (
                  <PasteTokenDialog broker={b} onDone={() => qc.invalidateQueries({ queryKey: ["brokers"] })} />
                )}
                {b.status === "connected" && (
                  <>
                    <Button variant="outline" onClick={() => sync.mutate(b.name)} disabled={sync.isPending}>
                      <RefreshCw className={`h-4 w-4 ${sync.isPending ? "animate-spin" : ""}`} /> Sync now
                    </Button>
                    <Button variant="ghost" className="text-destructive" onClick={() => disconnect.mutate(b.name)}>
                      <Unplug className="h-4 w-4" /> Disconnect
                    </Button>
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

function PasteTokenDialog({ broker, onDone }: { broker: Broker; onDone: () => void }) {
  const [open, setOpen] = useState(false);
  const [token, setToken] = useState("");
  const submit = useMutation({
    mutationFn: async () => api.post(`/api/brokers/${broker.name}/token`, { token }),
    onSuccess: () => {
      toast.success("Connected.");
      setOpen(false);
      setToken("");
      onDone();
    },
    onError: (e) => toast.error(apiError(e)),
  });
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <Button onClick={() => setOpen(true)}><Plug className="h-4 w-4" /> Paste token</Button>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Paste {broker.display_name} token</DialogTitle>
          <DialogDescription>
            Get your access token from the broker's developer portal. See <Link to="/settings/help" className="text-primary underline">setup help</Link>.
          </DialogDescription>
        </DialogHeader>
        <Input
          placeholder={broker.name === "groww" ? "<api_key>:<access_token>" : "Paste token here"}
          value={token}
          onChange={(e) => setToken(e.target.value)}
        />
        <DialogFooter>
          <Button onClick={() => submit.mutate()} disabled={!token || submit.isPending}>
            Save
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
