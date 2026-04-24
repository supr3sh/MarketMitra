import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Loader2, MailCheck, MailWarning } from "lucide-react";
import { api, apiError } from "@/lib/api";

export default function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [state, setState] = useState<"loading" | "ok" | "error">("loading");
  const [message, setMessage] = useState("");

  useEffect(() => {
    const token = params.get("token");
    if (!token) {
      setState("error");
      setMessage("Missing verification token.");
      return;
    }
    api
      .post("/auth/verify", { token })
      .then(() => {
        setState("ok");
        setMessage("Your email is verified. You can now sign in.");
      })
      .catch((e) => {
        setState("error");
        setMessage(apiError(e));
      });
  }, [params]);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          {state === "loading" && <Loader2 className="h-5 w-5 animate-spin text-primary" />}
          {state === "ok" && <MailCheck className="h-5 w-5 text-bull" />}
          {state === "error" && <MailWarning className="h-5 w-5 text-destructive" />}
          Verify email
        </CardTitle>
        <CardDescription>{message || "Verifying your email address..."}</CardDescription>
      </CardHeader>
      <CardContent>
        <Link to="/auth/login" className="text-sm font-medium text-primary hover:underline">
          Continue to sign in →
        </Link>
      </CardContent>
    </Card>
  );
}
