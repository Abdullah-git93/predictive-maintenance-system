import { useEffect, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { AlertTriangle, LayoutGrid, Settings } from "lucide-react";
import { useLiveData } from "../context/LiveDataContext";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutGrid, end: true },
  { to: "/alerts", label: "Alerts", icon: AlertTriangle, end: false },
  { to: "/admin", label: "Admin", icon: Settings, end: false },
];

export default function Layout() {
  const { connected } = useLiveData();
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-60 shrink-0 flex-col border-r border-steel bg-panel/60 px-4 py-6">
        <div className="mb-8 flex items-center gap-2.5 px-1">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-datablue to-excellent font-display text-base font-bold text-void">
            C
          </div>
          <div>
            <div className="font-display text-sm font-semibold text-ink">CemGuard AI</div>
            <div className="text-[10px] uppercase tracking-wide text-faint">Reliability Decision Support</div>
          </div>
        </div>

        <nav className="flex flex-col gap-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition ${
                  isActive ? "bg-panel2 text-ink" : "text-muted hover:bg-panel2/60 hover:text-ink"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="mt-auto rounded-lg border border-steel bg-panel2/60 px-3 py-2.5 text-[11px] leading-relaxed text-faint">
          Obajana Plant
          <br />
          Reference Deployment
        </div>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-steel bg-panel/40 px-6 py-3">
          <div className="flex items-center gap-2 text-xs">
            <span
              className={`h-2 w-2 rounded-full ${connected ? "bg-excellent animate-pulseGlow" : "bg-critical"}`}
            />
            <span
              className={`font-mono uppercase tracking-wide ${connected ? "text-excellent" : "text-critical"}`}
            >
              {connected ? "Live" : "Reconnecting..."}
            </span>
          </div>
          <div className="font-mono text-xs tabular text-muted">
            {now.toLocaleString([], {
              weekday: "short",
              month: "short",
              day: "numeric",
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </div>
        </header>
        <main className="flex-1 overflow-y-auto px-6 py-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
