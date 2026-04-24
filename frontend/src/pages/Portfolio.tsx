import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { Plus, Upload, Trash2 } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, apiError } from "@/lib/api";
import { fmtINR, fmtPct } from "@/lib/format";

type Holding = {
  id: string;
  ticker: string;
  quantity: number;
  avg_price: number;
  source: string;
};

const addSchema = z.object({
  ticker: z.string().min(1).max(32),
  quantity: z.coerce.number().positive(),
  avg_price: z.coerce.number().positive(),
});
type AddForm = z.infer<typeof addSchema>;

export default function PortfolioPage() {
  const qc = useQueryClient();
  const { data: analysis } = useQuery({
    queryKey: ["portfolio-analysis"],
    queryFn: async () => (await api.get("/api/portfolio/analysis")).data,
  });

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Portfolio</h1>
        <p className="text-sm text-muted-foreground">
          Add stocks manually or import a CSV from your broker. We auto-detect Zerodha, Groww, Upstox and INDmoney formats.
        </p>
      </header>

      <Tabs defaultValue="holdings">
        <TabsList>
          <TabsTrigger value="holdings">Holdings</TabsTrigger>
          <TabsTrigger value="add">Add stock</TabsTrigger>
          <TabsTrigger value="import">CSV import</TabsTrigger>
        </TabsList>

        <TabsContent value="holdings">
          <HoldingsTable holdings={analysis?.holdings ?? []} onChanged={() => qc.invalidateQueries({ queryKey: ["portfolio-analysis"] })} />
        </TabsContent>

        <TabsContent value="add">
          <AddForm onAdded={() => qc.invalidateQueries({ queryKey: ["portfolio-analysis"] })} />
        </TabsContent>

        <TabsContent value="import">
          <ImportCsv onImported={() => qc.invalidateQueries({ queryKey: ["portfolio-analysis"] })} />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function HoldingsTable({ holdings, onChanged }: { holdings: any[]; onChanged: () => void }) {
  const remove = useMutation({
    mutationFn: async (id: string) => api.delete(`/api/portfolio/${id}`),
    onSuccess: () => {
      toast.success("Removed.");
      onChanged();
    },
    onError: (e) => toast.error(apiError(e)),
  });

  if (!holdings.length) {
    return (
      <Card>
        <CardContent className="py-10 text-center">
          <p className="text-sm text-muted-foreground">You don't have any holdings yet. Add one or import a CSV.</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardContent className="p-0">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Ticker</TableHead>
              <TableHead>Qty</TableHead>
              <TableHead>Avg</TableHead>
              <TableHead>LTP</TableHead>
              <TableHead>Value</TableHead>
              <TableHead>P&L</TableHead>
              <TableHead className="w-12" />
            </TableRow>
          </TableHeader>
          <TableBody>
            {holdings.map((h) => (
              <TableRow key={h.ticker}>
                <TableCell className="font-mono font-semibold">{h.ticker}</TableCell>
                <TableCell className="num">{h.quantity}</TableCell>
                <TableCell className="num">{fmtINR(h.avg_price)}</TableCell>
                <TableCell className="num">{fmtINR(h.ltp)}</TableCell>
                <TableCell className="num">{fmtINR(h.value)}</TableCell>
                <TableCell className={`num ${h.pnl >= 0 ? "text-bull" : "text-bear"}`}>
                  {fmtINR(h.pnl)} ({fmtPct(h.pnl_pct)})
                </TableCell>
                <TableCell>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-8 w-8 text-muted-foreground hover:text-destructive"
                    onClick={() => remove.mutate(h.id ?? h.ticker)}
                    aria-label="Remove holding"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function AddForm({ onAdded }: { onAdded: () => void }) {
  const { register, handleSubmit, reset, formState: { errors, isSubmitting } } = useForm<AddForm>({ resolver: zodResolver(addSchema) });

  const onSubmit = async (values: AddForm) => {
    try {
      await api.post<Holding>("/api/portfolio", values);
      toast.success("Added to your portfolio.");
      reset();
      onAdded();
    } catch (e) {
      toast.error(apiError(e));
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Add a stock</CardTitle>
        <CardDescription>Enter the NSE ticker (e.g. RELIANCE, TCS, INFY).</CardDescription>
      </CardHeader>
      <CardContent>
        <form className="grid gap-4 md:grid-cols-3" onSubmit={handleSubmit(onSubmit)}>
          <div className="space-y-1.5">
            <Label htmlFor="ticker">Ticker</Label>
            <Input id="ticker" placeholder="RELIANCE" {...register("ticker")} />
            {errors.ticker && <p className="text-xs text-destructive">{errors.ticker.message}</p>}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="quantity">Quantity</Label>
            <Input id="quantity" type="number" step="any" {...register("quantity")} />
            {errors.quantity && <p className="text-xs text-destructive">{errors.quantity.message}</p>}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="avg_price">Avg buy price (₹)</Label>
            <Input id="avg_price" type="number" step="any" {...register("avg_price")} />
            {errors.avg_price && <p className="text-xs text-destructive">{errors.avg_price.message}</p>}
          </div>
          <div className="md:col-span-3">
            <Button type="submit" disabled={isSubmitting}>
              <Plus className="h-4 w-4" /> Add to portfolio
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

function ImportCsv({ onImported }: { onImported: () => void }) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const upload = async (file: File) => {
    setBusy(true);
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/api/portfolio/import", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setResult(data);
      toast.success(`Imported ${data.inserted + data.updated} holdings (${data.detected_format}).`);
      onImported();
    } catch (e) {
      toast.error(apiError(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>CSV import</CardTitle>
        <CardDescription>
          Drop your broker's holdings export. We try Zerodha, Groww, Upstox, INDmoney columns automatically.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div
          className="rounded-lg border-2 border-dashed border-border p-8 text-center"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            const f = e.dataTransfer.files?.[0];
            if (f) upload(f);
          }}
        >
          <Upload className="mx-auto h-6 w-6 text-muted-foreground" />
          <p className="mt-2 text-sm text-muted-foreground">Drop a CSV here, or</p>
          <input
            ref={inputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) upload(f);
            }}
          />
          <Button variant="outline" size="sm" className="mt-2" onClick={() => inputRef.current?.click()} disabled={busy}>
            {busy ? "Uploading..." : "Choose file"}
          </Button>
        </div>

        {result && (
          <div className="rounded-md border border-border/60 p-4 text-sm">
            <div>Detected format: <strong>{result.detected_format}</strong></div>
            <div>Inserted: <strong>{result.inserted}</strong> · Updated: <strong>{result.updated}</strong> · Skipped: <strong>{result.skipped}</strong></div>
          </div>
        )}

        <div className="rounded-md bg-muted/40 p-3 text-xs text-muted-foreground">
          <p className="mb-1 font-medium text-foreground">Native MarketMitra format:</p>
          <code>ticker,quantity,avg_price,buy_date,sector</code>
        </div>
      </CardContent>
    </Card>
  );
}
