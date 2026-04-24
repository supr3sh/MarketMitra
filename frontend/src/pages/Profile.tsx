import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Download, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { useAuth } from "@/contexts/AuthContext";
import { api, apiError } from "@/lib/api";

export default function ProfilePage() {
  const { user, refresh } = useAuth();
  const [name, setName] = useState(user?.full_name ?? "");

  const save = useMutation({
    mutationFn: async () => api.patch("/auth/users/me", { full_name: name }),
    onSuccess: async () => {
      toast.success("Saved.");
      await refresh();
    },
    onError: (e) => toast.error(apiError(e)),
  });

  const exportData = async () => {
    const r = await api.get("/api/gdpr/export", { responseType: "blob" });
    const url = URL.createObjectURL(r.data as Blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "marketmitra-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Profile</h1>
        <p className="text-sm text-muted-foreground">Manage your account, data and security.</p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle>Account</CardTitle>
          <CardDescription>Verified: {user?.is_verified ? "yes" : "no"}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1.5">
            <Label>Email</Label>
            <Input value={user?.email ?? ""} disabled />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="name">Full name</Label>
            <Input id="name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <Button onClick={() => save.mutate()} disabled={save.isPending}>Save changes</Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Your data</CardTitle>
          <CardDescription>Per DPDP Act 2023, you can export or delete your data at any time.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={exportData}>
            <Download className="h-4 w-4" /> Export my data
          </Button>
          <DeleteAccount />
        </CardContent>
      </Card>
    </div>
  );
}

function DeleteAccount() {
  const [confirm, setConfirm] = useState("");
  const del = useMutation({
    mutationFn: async () => api.post("/api/gdpr/delete-account", { confirm }),
    onSuccess: () => {
      toast.success("Account deleted.");
      window.location.href = "/auth/login";
    },
    onError: (e) => toast.error(apiError(e)),
  });
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="destructive">
          <Trash2 className="h-4 w-4" /> Delete account
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Delete account permanently</DialogTitle>
          <DialogDescription>
            This removes all your holdings, alerts, broker links and preferences. There's no undo.
            Type <strong>delete my account</strong> below to confirm.
          </DialogDescription>
        </DialogHeader>
        <Input value={confirm} onChange={(e) => setConfirm(e.target.value)} placeholder="delete my account" />
        <DialogFooter>
          <Button variant="destructive" disabled={confirm !== "delete my account" || del.isPending} onClick={() => del.mutate()}>
            Permanently delete
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
