import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Key, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { api, apiError } from "@/lib/api";

type Prefs = {
  llm_provider: string | null;
  llm_keys_set: Record<string, boolean>;
};

const PROVIDERS = [
  { id: "noop", label: "Rule-based (no AI)" },
  { id: "gemini", label: "Google Gemini (free tier)" },
  { id: "groq", label: "Groq (free tier)" },
  { id: "ollama", label: "Ollama (local)" },
];

export default function ApiKeysPage() {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["llm-prefs"],
    queryFn: async () => (await api.get<Prefs>("/api/notifications/llm")).data,
  });
  const [provider, setProvider] = useState<string>("noop");
  const [key, setKey] = useState("");

  useEffect(() => { if (data?.llm_provider) setProvider(data.llm_provider); }, [data]);

  const saveProvider = useMutation({
    mutationFn: async (p: string) => api.patch("/api/notifications/llm", { provider: p }),
    onSuccess: () => { toast.success("Provider saved."); qc.invalidateQueries({ queryKey: ["llm-prefs"] }); },
    onError: (e) => toast.error(apiError(e)),
  });

  const saveKey = useMutation({
    mutationFn: async () => api.put(`/api/notifications/llm/keys/${provider}`, { value: key }),
    onSuccess: () => { toast.success("API key saved."); setKey(""); qc.invalidateQueries({ queryKey: ["llm-prefs"] }); },
    onError: (e) => toast.error(apiError(e)),
  });

  const deleteKey = useMutation({
    mutationFn: async (p: string) => api.delete(`/api/notifications/llm/keys/${p}`),
    onSuccess: () => { toast.success("API key removed."); qc.invalidateQueries({ queryKey: ["llm-prefs"] }); },
  });

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">API keys</h1>
        <p className="text-sm text-muted-foreground">
          Bring your own LLM key. Keys are encrypted at rest with Fernet and never leave your server.
        </p>
      </header>

      <Card>
        <CardHeader><CardTitle>LLM provider</CardTitle><CardDescription>Used to summarize news and generate buy/sell rationales.</CardDescription></CardHeader>
        <CardContent className="space-y-4">
          <div>
            <Label>Active provider</Label>
            <div className="mt-1 flex gap-2">
              <Select value={provider} onValueChange={setProvider}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {PROVIDERS.map((p) => (
                    <SelectItem key={p.id} value={p.id}>{p.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button onClick={() => saveProvider.mutate(provider)} disabled={saveProvider.isPending}>Save</Button>
            </div>
          </div>

          {provider !== "noop" && provider !== "ollama" && (
            <div>
              <Label className="flex items-center gap-2"><Key className="h-4 w-4" /> {PROVIDERS.find((p) => p.id === provider)?.label} API key</Label>
              <div className="mt-1 flex gap-2">
                <Input type="password" value={key} onChange={(e) => setKey(e.target.value)} placeholder={data?.llm_keys_set[provider] ? "•••••••• (saved)" : "Paste API key"} />
                <Button onClick={() => saveKey.mutate()} disabled={!key || saveKey.isPending}>Save key</Button>
                {data?.llm_keys_set[provider] && (
                  <Button variant="ghost" className="text-destructive" onClick={() => deleteKey.mutate(provider)}>
                    <Trash2 className="h-4 w-4" />
                  </Button>
                )}
              </div>
            </div>
          )}

          {provider === "ollama" && (
            <p className="text-xs text-muted-foreground">
              Ollama is read from server env (<code>OLLAMA_URL</code>, <code>OLLAMA_MODEL</code>). It only works on your local install or self-hosted server.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
