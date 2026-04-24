import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Send, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Separator } from "@/components/ui/separator";
import { api, apiError } from "@/lib/api";

type Prefs = {
  inapp_enabled: boolean;
  email_enabled: boolean;
  telegram_enabled: boolean;
  sms_enabled: boolean;
  email_recipients: string[];
  telegram_chat_id: string | null;
  telegram_bot_username: string | null;
  telegram_token_set: boolean;
  phone_e164: string | null;
  alert_types: Record<string, boolean>;
  quiet_hours_enabled: boolean;
  quiet_hours_start: string | null;
  quiet_hours_end: string | null;
  quiet_hours_tz: string;
};

const TYPES: Array<[keyof Prefs["alert_types"] | string, string]> = [
  ["price_movement", "Price moves on my holdings"],
  ["news_impact", "Strong news impact on my holdings"],
  ["ipo", "High-scoring upcoming IPOs"],
  ["risk", "Portfolio risk warnings"],
  ["daily_digest", "Daily morning digest"],
];

export default function NotificationsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["prefs"],
    queryFn: async () => (await api.get<Prefs>("/api/notifications")).data,
  });
  const [local, setLocal] = useState<Prefs | null>(null);
  useEffect(() => { if (data) setLocal(data); }, [data]);

  const save = useMutation({
    mutationFn: async (patch: Partial<Prefs>) => api.patch("/api/notifications", patch),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["prefs"] }); },
    onError: (e) => toast.error(apiError(e)),
  });

  const test = useMutation({
    mutationFn: async () => api.post("/api/notifications/test"),
    onSuccess: () => toast.success("Test sent."),
    onError: (e) => toast.error(apiError(e)),
  });

  if (!local) return <p className="text-sm text-muted-foreground">Loading...</p>;

  const update = (patch: Partial<Prefs>) => {
    const merged = { ...local, ...patch };
    setLocal(merged);
    save.mutate(patch);
  };

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Notifications</h1>
          <p className="text-sm text-muted-foreground">Control which channels and which alert types you receive.</p>
        </div>
        <Button variant="outline" onClick={() => test.mutate()} disabled={test.isPending}>
          <Send className="h-4 w-4" /> Send test
        </Button>
      </header>

      <Card>
        <CardHeader><CardTitle>Channels</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <ChannelRow label="In-app" desc="Always recommended" checked={local.inapp_enabled} onChange={(v) => update({ inapp_enabled: v })} />
          <ChannelRow label="Email" desc="Sends to all addresses below" checked={local.email_enabled} onChange={(v) => update({ email_enabled: v })} />
          <ChannelRow
            label="Telegram"
            desc={local.telegram_token_set ? `Bot: @${local.telegram_bot_username}` : "Set up your bot first → Settings → Telegram"}
            checked={local.telegram_enabled}
            onChange={(v) => update({ telegram_enabled: v })}
            disabled={!local.telegram_token_set}
          />
          <ChannelRow label="SMS (stub)" desc="Logged only — no real provider yet" checked={local.sms_enabled} onChange={(v) => update({ sms_enabled: v })} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Email recipients</CardTitle><CardDescription>Anyone in this list receives every alert.</CardDescription></CardHeader>
        <CardContent>
          <EmailList list={local.email_recipients} onChange={(list) => update({ email_recipients: list })} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Phone number (SMS)</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          <Input
            placeholder="+919876543210"
            defaultValue={local.phone_e164 ?? ""}
            onBlur={(e) => update({ phone_e164: e.currentTarget.value || null })}
          />
          <p className="text-xs text-muted-foreground">E.164 format. SMS is stubbed for now (logged in the backend).</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Which alerts?</CardTitle></CardHeader>
        <CardContent className="space-y-3">
          {TYPES.map(([key, label]) => (
            <div key={key as string} className="flex items-center justify-between">
              <Label className="text-sm font-normal">{label}</Label>
              <Switch
                checked={local.alert_types[key as string] ?? true}
                onCheckedChange={(v) => update({ alert_types: { ...local.alert_types, [key as string]: v } })}
              />
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Quiet hours</CardTitle><CardDescription>Skip non-critical alerts during these hours (red alerts always fire).</CardDescription></CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <Label>Enable quiet hours</Label>
            <Switch checked={local.quiet_hours_enabled} onCheckedChange={(v) => update({ quiet_hours_enabled: v })} />
          </div>
          <Separator />
          <div className="grid grid-cols-3 gap-3">
            <div>
              <Label className="text-xs">Start</Label>
              <Input type="time" defaultValue={local.quiet_hours_start ?? "22:00"} onBlur={(e) => update({ quiet_hours_start: e.currentTarget.value })} />
            </div>
            <div>
              <Label className="text-xs">End</Label>
              <Input type="time" defaultValue={local.quiet_hours_end ?? "08:00"} onBlur={(e) => update({ quiet_hours_end: e.currentTarget.value })} />
            </div>
            <div>
              <Label className="text-xs">Timezone</Label>
              <Input defaultValue={local.quiet_hours_tz} onBlur={(e) => update({ quiet_hours_tz: e.currentTarget.value })} />
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

function ChannelRow({ label, desc, checked, onChange, disabled }: { label: string; desc: string; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div>
        <div className="text-sm font-medium">{label}</div>
        <div className="text-xs text-muted-foreground">{desc}</div>
      </div>
      <Switch checked={checked} onCheckedChange={onChange} disabled={disabled} />
    </div>
  );
}

function EmailList({ list, onChange }: { list: string[]; onChange: (l: string[]) => void }) {
  const [draft, setDraft] = useState("");
  return (
    <div className="space-y-2">
      {list.map((e, idx) => (
        <div key={idx} className="flex items-center justify-between rounded-md border border-border/60 p-2">
          <span className="text-sm">{e}</span>
          <Button size="icon" variant="ghost" className="h-7 w-7 text-destructive" onClick={() => onChange(list.filter((_, i) => i !== idx))}>
            <Trash2 className="h-3.5 w-3.5" />
          </Button>
        </div>
      ))}
      <div className="flex gap-2">
        <Input type="email" placeholder="add an email" value={draft} onChange={(e) => setDraft(e.target.value)} />
        <Button onClick={() => { if (draft) { onChange([...list, draft.trim()]); setDraft(""); } }}>
          <Plus className="h-4 w-4" /> Add
        </Button>
      </div>
    </div>
  );
}
