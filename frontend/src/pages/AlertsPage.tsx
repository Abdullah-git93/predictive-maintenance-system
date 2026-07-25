import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import { api } from "../api/client";
import StatusBadge from "../components/StatusBadge";
import type { Alert } from "../types";
import { formatDateTime, timeAgo } from "../utils/health";

type Filter = "unresolved" | "all" | "critical" | "warning";

const FILTERS: { key: Filter; label: string }[] = [
  { key: "unresolved", label: "Unresolved" },
  { key: "all", label: "All" },
  { key: "critical", label: "Critical" },
  { key: "warning", label: "Warning" },
];

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [filter, setFilter] = useState<Filter>("unresolved");
  const [loading, setLoading] = useState(true);
  const [resolvingId, setResolvingId] = useState<string | null>(null);

  function load() {
    const params =
      filter === "unresolved"
        ? { resolved: false }
        : filter === "critical"
        ? { severity: "critical" }
        : filter === "warning"
        ? { severity: "warning" }
        : undefined;
    api
      .getAlerts(params)
      .then(setAlerts)
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    setLoading(true);
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  async function handleResolve(alertId: string) {
    setResolvingId(alertId);
    try {
      await api.resolveAlert(alertId);
      load();
    } finally {
      setResolvingId(null);
    }
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex items-center justify-between">
        <h2 className="font-display text-lg font-semibold text-ink">Alerts</h2>
        <button
          onClick={load}
          className="flex items-center gap-1.5 rounded-lg border border-steel bg-panel2/60 px-3 py-1.5 text-xs text-muted hover:text-ink"
        >
          <RefreshCw size={13} /> Refresh
        </button>
      </div>

      <div className="flex gap-2">
        {FILTERS.map((f) => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
              filter === f.key ? "bg-datablue text-void" : "bg-panel2/60 text-muted hover:text-ink"
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex h-40 items-center justify-center font-mono text-sm text-muted">Loading alerts...</div>
      ) : alerts.length === 0 ? (
        <div className="rounded-xl border border-steel bg-panel p-8 text-center text-sm text-faint">
          No alerts to show.
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {alerts.map((a) => (
            <div key={a.id} className="flex items-start gap-3 rounded-xl border border-steel bg-panel p-4">
              <div
                className={`mt-1 h-2 w-2 shrink-0 rounded-full ${
                  a.severity === "critical" ? "bg-critical" : "bg-warning"
                }`}
              />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Link
                      to={`/machines/${a.machine_id}`}
                      className="font-display text-sm font-semibold text-ink hover:underline"
                    >
                      {a.machine_name}
                    </Link>
                    <StatusBadge risk={a.severity} size="sm" />
                  </div>
                  <span className="font-mono text-[11px] text-faint">
                    {timeAgo(a.created_at)} · {formatDateTime(a.created_at)}
                  </span>
                </div>
                <div className="mt-1.5 text-sm text-muted">{a.message}</div>
                <div className="mt-1 text-xs text-faint">{a.recommendation}</div>
                <div className="mt-2 flex items-center gap-2">
                  {a.resolved ? (
                    <span className="text-[11px] text-excellent">
                      Resolved {a.resolved_at ? timeAgo(a.resolved_at) : ""}
                    </span>
                  ) : (
                    <button
                      onClick={() => handleResolve(a.id)}
                      disabled={resolvingId === a.id}
                      className="rounded-lg border border-steel bg-panel2/60 px-3 py-1 text-[11px] text-muted transition hover:text-ink disabled:opacity-40"
                    >
                      {resolvingId === a.id ? "Resolving..." : "Mark Resolved"}
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
