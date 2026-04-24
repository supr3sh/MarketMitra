import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bot, Check, MessageSquare } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, apiError } from "@/lib/api";

type Step = 1 | 2 | 3 | 4;

export default function TelegramPage() {
  const qc = useQueryClient();
  const [step, setStep] = useState<Step>(1);
  const [token, setToken] = useState("");
  const [botUsername, setBotUsername] = useState("");

  const verifyToken = useMutation({
    mutationFn: async () => api.post<{ bot_username: string }>("/api/telegram/verify-token", { token }),
    onSuccess: (r) => {
      setBotUsername(r.data.bot_username);
      setStep(2);
    },
    onError: (e) => toast.error(apiError(e)),
  });

  const captureChat = useMutation({
    mutationFn: async () => api.post<{ chat_id: string }>("/api/telegram/capture-chat", { token }),
    onSuccess: () => { setStep(4); qc.invalidateQueries({ queryKey: ["prefs"] }); toast.success("Telegram connected!"); },
    onError: (e) => toast.error(apiError(e)),
  });

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Telegram bot setup</h1>
        <p className="text-sm text-muted-foreground">A 4-step wizard to wire your personal Telegram bot.</p>
      </header>

      <ol className="flex flex-wrap gap-2 text-xs">
        {[1, 2, 3, 4].map((i) => (
          <li key={i} className={`rounded-full border px-3 py-1 ${step >= i ? "border-primary bg-primary/10 text-primary" : "border-border text-muted-foreground"}`}>
            Step {i}
          </li>
        ))}
      </ol>

      {step === 1 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Bot className="h-5 w-5" /> Create a bot via BotFather</CardTitle>
            <CardDescription>Open Telegram and start a chat with @BotFather.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <ol className="list-decimal space-y-1 pl-5">
              <li>Send <code>/newbot</code> to @BotFather.</li>
              <li>Pick a name (e.g. <em>MarketMitra Alerts</em>) and a username ending in <code>bot</code>.</li>
              <li>Copy the HTTP API token (e.g. <code>123456:ABC-DEF...</code>).</li>
            </ol>
            <Label className="mt-3 block">Paste the token</Label>
            <div className="flex gap-2">
              <Input value={token} onChange={(e) => setToken(e.target.value)} placeholder="123456789:ABCdefGhIJK..." />
              <Button disabled={!token || verifyToken.isPending} onClick={() => verifyToken.mutate()}>Verify</Button>
            </div>
          </CardContent>
        </Card>
      )}

      {step === 2 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Check className="h-5 w-5 text-bull" /> Bot verified: @{botUsername}</CardTitle>
            <CardDescription>Now open your bot and tap <strong>Start</strong>.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <a className="text-primary hover:underline" href={`https://t.me/${botUsername}`} target="_blank" rel="noreferrer">
              Open https://t.me/{botUsername} →
            </a>
            <p>Send any message — for example <code>/start</code>.</p>
            <Button onClick={() => setStep(3)}>I've sent a message</Button>
          </CardContent>
        </Card>
      )}

      {step === 3 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><MessageSquare className="h-5 w-5" /> Capture your chat ID</CardTitle>
            <CardDescription>We'll fetch your chat ID from Telegram getUpdates.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={() => captureChat.mutate()} disabled={captureChat.isPending}>
              Capture chat ID
            </Button>
          </CardContent>
        </Card>
      )}

      {step === 4 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Check className="h-5 w-5 text-bull" /> All set!</CardTitle>
            <CardDescription>Your bot will deliver alerts based on your notification preferences.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild><a href="/settings/notifications">Configure alerts</a></Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
