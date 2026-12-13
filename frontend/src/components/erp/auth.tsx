"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Eye, EyeOff } from "lucide-react";
import { FormField, Input } from "@/components/forms";
import { Button, IconButton } from "@/components/ui";
import { Card, PageHeader } from "@/components/layout";
import { Alert, LoadingState, ErrorState } from "@/components/feedback";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { signIn, recover, reset, renew, logout } from "@/lib/auth/actions";
import "./workspace.css";
import { BrandLogo } from "./brand";

const offline = "Unable to reach the service. Please try again.";
export function Entry({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <main className="erp min-h-dvh grid place-items-center px-4 py-20">
      <div className="absolute right-4 top-4">
        <ThemeSwitcher />
      </div>
      <Card className="erp-entry w-full max-w-md md:max-w-[900px] grid md:grid-cols-2 overflow-hidden">
        <div className="erp-banner hidden md:block" aria-hidden="true" />
        <div className="space-y-7 p-7 sm:p-10 lg:p-12">
          <BrandLogo className="w-48 sm:hidden" />
          <BrandLogo variant="tagline" className="hidden w-72 sm:block" />
          <PageHeader title={title} />
          {children}
        </div>
      </Card>
    </main>
  );
}
export function AuthForm({ mode }: { mode: "login" | "forgot" | "reset" }) {
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [done, setDone] = useState(false);
  const login = mode === "login",
    forgot = mode === "forgot";
  return (
    <Entry
      title={
        login
          ? "Sign in"
          : forgot
            ? "Recover your password"
            : "Reset your password"
      }
    >
      {done ? (
        <Alert tone="success">
          {forgot
            ? "Request received. Contact your administrator for recovery assistance."
            : "Your password has been changed."}
        </Alert>
      ) : (
        <form
          className="space-y-4"
          onSubmit={async (event) => {
            event.preventDefault();
            if (busy) return;
            setBusy(true);
            setMessage("");
            const data = new FormData(event.currentTarget);
            const email = String(data.get("email") ?? "");
            const password = String(data.get("password") ?? "");
            try {
              if (login) {
                const result = await signIn({ email, password });
                if (result.destination) {
                  sessionChanged();
                  window.location.replace(result.destination);
                  return;
                }
                setMessage(result.error || offline);
              } else if (forgot) {
                if (await recover(email)) setDone(true);
                else setMessage(offline);
              } else {
                const error = await reset(String(data.get("token")), password);
                if (error) setMessage(error);
                else {
                  sessionChanged();
                  setDone(true);
                }
              }
            } catch {
              setMessage(offline);
            } finally {
              setBusy(false);
            }
          }}
        >
          {forgot && (
            <Alert>
              Automatic recovery email is unavailable. Contact your
              administrator if you need a reset code.
            </Alert>
          )}
          {mode === "reset" ? (
            <FormField label="Reset code">
              {(props) => (
                <Input
                  {...props}
                  name="token"
                  required
                  autoComplete="one-time-code"
                />
              )}
            </FormField>
          ) : (
            <FormField label="Email">
              {(props) => (
                <Input
                  {...props}
                  name="email"
                  type="email"
                  required
                  autoComplete="username"
                />
              )}
            </FormField>
          )}
          {!forgot && (
            <FormField
              label={
                login ? "Password" : "New password (at least 10 characters)"
              }
            >
              {(props) => (
                <div className="relative">
                  <Input
                    {...props}
                    name="password"
                    className="pr-12"
                    minLength={login ? undefined : 10}
                    required
                    type={visible ? "text" : "password"}
                    autoComplete={login ? "current-password" : "new-password"}
                  />
                  <IconButton
                    label={visible ? "Hide password" : "Show password"}
                    className="absolute top-0 right-0"
                    onClick={() => setVisible(!visible)}
                  >
                    {visible ? <EyeOff /> : <Eye />}
                  </IconButton>
                </div>
              )}
            </FormField>
          )}
          {message && <Alert tone="error">{message}</Alert>}
          <Button loading={busy} type="submit" className="w-full">
            {login
              ? "Sign in"
              : forgot
                ? "Request recovery"
                : "Change password"}
          </Button>
        </form>
      )}
      <div className="flex flex-wrap justify-between gap-3 text-label-lg text-accent-foreground">
        <Link href={login ? "/forgot-password" : "/login"}>
          {login ? "Forgot password?" : "Back to sign in"}
        </Link>
        {forgot && <Link href="/reset-password">Enter reset code</Link>}
      </div>
    </Entry>
  );
}
let renewal: ReturnType<typeof renew> | undefined;
export function restore() {
  renewal ??= renew().finally(() => {
    renewal = undefined;
  });
  return renewal;
}
export function SessionProblem({ state }: { state: "renew" | "unavailable" }) {
  const [failed, setFailed] = useState(state === "unavailable");
  useEffect(() => {
    if (state !== "renew") return;
    let active = true;
    restore()
      .then((result) => {
        if (!active) return;
        if (result === "expired") sessionChanged();
        if (result === "unavailable") setFailed(true);
        else
          window.location.replace(
            result === "ok"
              ? window.location.pathname + "?renewed=1"
              : "/login",
          );
      })
      .catch(() => setFailed(true));
    return () => {
      active = false;
    };
  }, [state]);
  return failed ? (
    <Entry title="Session unavailable">
      <ErrorState message={offline} retry={() => location.reload()} />
      <Link href="/login">Sign in again</Link>
    </Entry>
  ) : (
    <LoadingState label="Restoring your session" />
  );
}
function sessionChanged() {
  for (const key of Object.keys(sessionStorage)) {
    if (key.startsWith("pw-branch-") || key.startsWith("pw-dashboard-"))
      sessionStorage.removeItem(key);
  }
  localStorage.setItem("pw-session", String(Date.now()));
}
export async function signOut() {
  const revoked = await logout();
  sessionChanged();
  window.location.replace(revoked ? "/login" : "/login?revocation=failed");
}
export function LogoutButton() {
  const [failed, setFailed] = useState(false);
  return (
    <>
      {failed && <Alert tone="error">{offline}</Alert>}
      <Button
        variant="secondary"
        onClick={() => signOut().catch(() => setFailed(true))}
      >
        Sign out
      </Button>
    </>
  );
}
