import { Outlet, NavLink } from "react-router-dom";
import { Logo } from "./Logo";
import { Disclaimer } from "./Disclaimer";

export function AuthLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="flex items-center justify-between px-6 py-5">
        <NavLink to="/" className="flex items-center gap-2">
          <Logo size={32} />
          <span className="text-lg font-bold tracking-tight">MarketMitra</span>
        </NavLink>
      </header>
      <main className="flex flex-1 items-center justify-center px-4 py-12">
        <div className="w-full max-w-md">
          <Outlet />
        </div>
      </main>
      <footer className="border-t border-border bg-card/40 py-4">
        <Disclaimer />
      </footer>
    </div>
  );
}
