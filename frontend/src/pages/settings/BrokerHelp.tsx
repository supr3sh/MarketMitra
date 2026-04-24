import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ExternalLink } from "lucide-react";

const guides = [
  {
    name: "Upstox",
    type: "OAuth",
    steps: [
      "Sign in to Upstox Developer Console.",
      "Create a new app; set the redirect URL to <code>{API_URL}/api/brokers/upstox/callback</code>.",
      "Copy the <strong>API Key</strong> and <strong>API Secret</strong> into your operator's <code>.env</code>.",
      "On MarketMitra → Settings → Brokers → Upstox → Connect.",
    ],
  },
  {
    name: "Angel One (SmartAPI)",
    type: "Token paste",
    steps: [
      "Go to https://smartapi.angelbroking.com/ and log in.",
      "Generate a new API key and a session JWT.",
      "Paste the JWT into MarketMitra → Settings → Brokers → Angel One.",
      "Note: Angel One JWTs expire daily — re-paste when sync starts failing.",
    ],
  },
  {
    name: "INDmoney",
    type: "Token paste (no public API)",
    steps: [
      "INDmoney does not publish a public retail-broker API.",
      "You'll need a developer token from the INDmoney dev portal (requires KYC + IP whitelist).",
      "Whitelist the public IP shown on Settings → Brokers → INDmoney.",
      "Paste the token. Sync will return a clear error until INDmoney exposes a holdings endpoint — use CSV import meanwhile.",
    ],
  },
  {
    name: "Groww",
    type: "Token paste (paid)",
    steps: [
      "Groww's portfolio API requires a paid Groww API subscription.",
      "Go to groww.in/developer and generate the API key + access token.",
      "Paste them as <code>API_KEY:ACCESS_TOKEN</code> in MarketMitra → Settings → Brokers → Groww.",
      "If you don't want to pay, use CSV import — Groww's holdings export is auto-detected.",
    ],
  },
];

export default function BrokerHelpPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Broker setup help</h1>
        <p className="text-sm text-muted-foreground">Step-by-step instructions for each supported broker.</p>
      </header>

      <div className="space-y-4">
        {guides.map((g) => (
          <Card key={g.name}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>{g.name}</CardTitle>
                <Badge variant="outline">{g.type}</Badge>
              </div>
              <CardDescription>How to connect {g.name} to MarketMitra.</CardDescription>
            </CardHeader>
            <CardContent>
              <ol className="list-decimal space-y-2 pl-5 text-sm">
                {g.steps.map((s, i) => (
                  <li key={i} dangerouslySetInnerHTML={{ __html: s }} />
                ))}
              </ol>
            </CardContent>
          </Card>
        ))}
      </div>

      <p className="text-xs text-muted-foreground">
        Need a broker we don't yet support? Open an issue on{" "}
        <a className="text-primary hover:underline" href="https://github.com/" target="_blank" rel="noreferrer">
          GitHub <ExternalLink className="inline h-3 w-3" />
        </a>
      </p>
    </div>
  );
}
