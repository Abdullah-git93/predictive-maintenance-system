import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api } from "../api/client";
import { useEquipmentMeta } from "../context/EquipmentMetaContext";
import StatusBadge from "../components/StatusBadge";
import TrendChart from "../components/TrendChart";
import HealthGauge from "../components/HealthGauge";
import type { Alert, MachineDetail, MaintenanceLog } from "../types";
import { RISK_HEX, formatDateTime, formatParamLabel, formatTime, timeAgo } from "../utils/health";

const POLL_MS = 4000;

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-steel bg-panel2/60 px-3 py-2.5">
      <div className="text-[10px] uppercase tracking-wide text-faint">{label}</div>
      <div className="mt-0.5 truncate font-mono text-sm text-ink">{value}</div>
    </div>
  );
}

export default function MachineDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { byType } = useEquipmentMeta();
  const [detail, setDetail] = useState<MachineDetail | null>(null);
  const [logs, setLogs] = useState<MaintenanceLog[]>([]);
  const [machineAlerts, setMachineAlerts] = useState<Alert[]>([]);
  const [actionText, setActionText] = useState("");
  const [performedBy, setPerformedBy] = useState("Engineer");
  const [submitting, setSubmitting] = useState(false);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    if (!id) return;
    const machineId = id;
    let cancelled = false;
    function poll() {
      api
        .getMachine(machineId)
        .then((d) => !cancelled && setDetail(d))
        .catch(() => !cancelled && setNotFound(true));
    }
    poll();
    const t = setInterval(poll, POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(t);
    };
  }, [id]);

  useEffect(() => {
    if (!id) return;
    const machineId = id;
    let cancelled = false;
    function loadExtras() {
      api.getMaintenanceLogs(machineId).then((l) => !cancelled && setLogs(l)).catch(() => {});
      api.getAlerts({ machine_id: machineId }).then((a) => !cancelled && setMachineAlerts(a)).catch(() => {});
    }
    loadExtras();
    const t = setInterval(loadExtras, 5000);
    return () => {
      cancelled = true;
      clearInterval(t);
    };
  }, [id]);

  async function handleAddLog(e: FormEvent) {
    e.preventDefault();
    if (!id || !actionText.trim()) return;
    const machineId = id;
    setSubmitting(true);
    try {
      const log = await api.addMaintenanceLog(machineId, actionText.trim(), performedBy.trim() || "Engineer");
      setLogs((prev) => [log, ...prev]);
      setActionText("");
    } finally {
      setSubmitting(false);
    }
  }

  if (notFound) {
    return (
      <div className="flex flex-col items-center gap-3 py-24 text-center">
        <div className="font-display text-lg text-ink">Machine not found</div>
        <Link to="/" className="text-sm text-datablue hover:underline">
          Back to overview
        </Link>
      </div>
    );
  }

  if (!detail) {
    return <div className="flex h-64 items-center justify-center font-mono text-sm text-muted">Loading...</div>;
  }

  const meta = byType[detail.equipment_type];
  const prediction = detail.latest_prediction;
  const risk = prediction?.risk_level ?? "excellent";
  const params = meta?.parameters ?? [];

  const healthTrend = detail.prediction_history.map((p) => ({ x: formatTime(p.timestamp), y: p.health_score }));
  const failureProbTrend = detail.prediction_history.map((p) => ({
    x: formatTime(p.timestamp),
    y: Math.round(p.failure_probability * 100),
  }));

  return (
    <div className="flex flex-col gap-6">
      <div>
        <Link to="/" className="inline-flex items-center gap-1.5 text-xs text-faint hover:text-muted">
          <ArrowLeft size={14} /> Back to overview
        </Link>
      </div>

      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-steel bg-panel/60 p-5 shadow-panel md:flex-row md:items-center">
        <div className="flex items-center gap-4">
          <HealthGauge value={prediction?.health_score ?? 100} color={RISK_HEX[risk]} size={128} label="HEALTH" />
          <div>
            <div className="font-display text-xl font-semibold text-ink">{detail.name}</div>
            <div className="mt-0.5 text-xs uppercase tracking-wide text-faint">{meta?.label ?? detail.equipment_type}</div>
            <div className="mt-2 flex items-center gap-2">
              <StatusBadge risk={risk} />
              {detail.sim_state.mode !== "normal" && (
                <span className="rounded-full bg-panel2 px-2.5 py-1 font-mono text-[11px] text-datablue">
                  {detail.sim_state.mode === "developing" ? "Fault developing" : "Restoring to normal"}
                  {detail.sim_state.failure_type ? ` — ${detail.sim_state.failure_type}` : ""}{" "}
                  ({Math.round(Math.min(1, detail.sim_state.progress) * 100)}%)
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-steel bg-panel p-5">
        <div className="flex items-center justify-between">
          <h3 className="font-display text-sm font-semibold text-ink">AI Diagnosis</h3>
          <span className="rounded-full bg-panel2 px-2.5 py-1 text-[10px] uppercase tracking-wide text-faint">
            {prediction?.model_type === "ml" ? "Trained ML Model" : "Rule-Based Scorer"}
          </span>
        </div>
        <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Metric label="Predicted Fault" value={prediction?.predicted_failure_type ?? "None"} />
          <Metric label="Confidence" value={`${Math.round((prediction?.confidence ?? 0) * 100)}%`} />
          <Metric label="Failure Probability" value={`${Math.round((prediction?.failure_probability ?? 0) * 100)}%`} />
          <Metric label="Est. Time to Failure" value={prediction?.estimated_time_to_failure ?? "—"} />
        </div>
        <div className="mt-4 rounded-lg border border-steel bg-panel2/60 p-3.5 text-sm leading-relaxed text-muted">
          {prediction?.recommendation ?? "No recommendation available yet."}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-steel bg-panel p-5">
          <h3 className="mb-2 font-display text-sm font-semibold text-ink">Health Score Trend</h3>
          <TrendChart data={healthTrend} color={RISK_HEX[risk]} height={200} showAxes showGrid domain={[0, 100]} />
        </div>
        <div className="rounded-xl border border-steel bg-panel p-5">
          <h3 className="mb-2 font-display text-sm font-semibold text-ink">Failure Probability Trend</h3>
          <TrendChart data={failureProbTrend} color="#4FA3FF" height={200} showAxes showGrid domain={[0, 100]} unit="%" />
        </div>
      </div>

      <div>
        <h3 className="mb-3 font-display text-sm font-semibold text-ink">Historical Sensor Charts</h3>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {params.map((p) => {
            const data = detail.reading_history.map((r) => ({
              x: formatTime(r.timestamp),
              y: r.payload[p.key] ?? 0,
            }));
            return (
              <div key={p.key} className="rounded-xl border border-steel bg-panel p-4">
                <div className="mb-1 flex items-center justify-between text-xs text-muted">
                  <span>{p.label}</span>
                  <span className="font-mono text-faint">{p.unit}</span>
                </div>
                <TrendChart data={data} color="#4FA3FF" height={110} showAxes unit={p.unit} />
              </div>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-steel bg-panel p-5">
          <h3 className="mb-3 font-display text-sm font-semibold text-ink">Maintenance History</h3>
          <form onSubmit={handleAddLog} className="mb-4 flex flex-col gap-2 sm:flex-row">
            <input
              value={performedBy}
              onChange={(e) => setPerformedBy(e.target.value)}
              placeholder="Performed by"
              className="rounded-lg border border-steel bg-panel2 px-3 py-2 text-sm text-ink placeholder:text-faint focus:border-datablue sm:w-36"
            />
            <input
              value={actionText}
              onChange={(e) => setActionText(e.target.value)}
              placeholder="Log a maintenance action..."
              className="flex-1 rounded-lg border border-steel bg-panel2 px-3 py-2 text-sm text-ink placeholder:text-faint focus:border-datablue"
            />
            <button
              type="submit"
              disabled={submitting || !actionText.trim()}
              className="rounded-lg bg-datablue px-4 py-2 text-sm font-medium text-void transition disabled:opacity-40"
            >
              Log
            </button>
          </form>
          <div className="flex flex-col gap-2 overflow-y-auto" style={{ maxHeight: 280 }}>
            {logs.length === 0 && <div className="text-sm text-faint">No maintenance logged yet.</div>}
            {logs.map((l) => (
              <div key={l.id} className="rounded-lg border border-steel bg-panel2/40 px-3 py-2 text-sm">
                <div className="text-ink">{l.action}</div>
                <div className="mt-1 font-mono text-[11px] text-faint">
                  {l.performed_by} · {formatDateTime(l.created_at)}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-steel bg-panel p-5">
          <h3 className="mb-3 font-display text-sm font-semibold text-ink">Recent Alerts</h3>
          <div className="flex flex-col gap-2 overflow-y-auto" style={{ maxHeight: 340 }}>
            {machineAlerts.length === 0 && <div className="text-sm text-faint">No alerts for this machine.</div>}
            {machineAlerts.map((a) => (
              <div key={a.id} className="rounded-lg border border-steel bg-panel2/40 px-3 py-2.5">
                <div className="flex items-center justify-between">
                  <StatusBadge risk={a.severity === "critical" ? "critical" : "warning"} size="sm" />
                  <span className="font-mono text-[11px] text-faint">{timeAgo(a.created_at)}</span>
                </div>
                <div className="mt-1.5 text-sm text-ink">
                  {a.predicted_failure_type ? formatParamLabel(a.predicted_failure_type) : "Condition"} —{" "}
                  {a.resolved ? "resolved" : "unresolved"}
                </div>
                <div className="mt-1 text-xs text-muted">{a.recommendation}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
