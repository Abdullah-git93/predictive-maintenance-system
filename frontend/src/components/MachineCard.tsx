import { Link } from "react-router-dom";
import { Cog, Flame, Hammer, Mountain, Package, RotateCw, type LucideIcon } from "lucide-react";
import type { MachineSummary, Prediction, RiskLevel } from "../types";
import StatusBadge from "./StatusBadge";
import TrendChart from "./TrendChart";
import { useEquipmentMeta } from "../context/EquipmentMetaContext";
import { formatParamLabel, RISK_HEX } from "../utils/health";

const ICONS: Record<string, LucideIcon> = {
  crusher: Hammer,
  raw_mill: Mountain,
  coal_mill: Flame,
  rotary_kiln: RotateCw,
  cement_mill: Cog,
  packing_machine: Package,
};

interface MachineCardProps {
  machine: MachineSummary;
  liveReading?: Record<string, number>;
  livePrediction?: Prediction;
  liveTrend: number[];
}

export default function MachineCard({ machine, liveReading, livePrediction, liveTrend }: MachineCardProps) {
  const { byType } = useEquipmentMeta();
  const meta = byType[machine.equipment_type];
  const reading = liveReading ?? machine.latest_reading?.payload ?? {};
  const prediction = livePrediction ?? machine.latest_prediction ?? undefined;
  const Icon = ICONS[machine.equipment_type] ?? Cog;

  const risk: RiskLevel = prediction?.risk_level ?? "excellent";
  const health = prediction?.health_score ?? 100;
  const trendData = liveTrend.map((y, i) => ({ x: i, y }));

  const displayParams =
    meta?.parameters.slice(0, 3) ??
    Object.keys(reading)
      .slice(0, 3)
      .map((k) => ({ key: k, label: formatParamLabel(k), unit: "" }));

  return (
    <Link
      to={`/machines/${machine.id}`}
      className="group relative flex flex-col overflow-hidden rounded-xl border border-steel bg-panel shadow-panel transition hover:border-steel2 hover:shadow-glow"
    >
      <div className="absolute left-0 top-0 h-full w-1" style={{ backgroundColor: RISK_HEX[risk] }} />

      <div className="flex items-start justify-between gap-3 px-4 pt-4">
        <div className="flex items-center gap-2.5">
          <div className="rounded-lg bg-panel2 p-2 text-muted">
            <Icon size={18} />
          </div>
          <div className="min-w-0">
            <div className="truncate font-display text-sm font-semibold text-ink">{machine.name}</div>
            <div className="truncate text-[11px] uppercase tracking-wide text-faint">
              {meta?.label ?? machine.equipment_type}
            </div>
          </div>
        </div>
        <StatusBadge risk={risk} size="sm" />
      </div>

      <div className="flex items-center gap-4 px-4 pt-3">
        <div className="font-mono text-3xl font-semibold tabular text-ink">{Math.round(health)}</div>
        <div className="h-10 flex-1">
          <TrendChart data={trendData} color={RISK_HEX[risk]} height={40} />
        </div>
      </div>

      <div className="mt-2 grid grid-cols-3 gap-2 border-t border-steel px-4 py-3">
        {displayParams.map((p) => (
          <div key={p.key} className="min-w-0">
            <div className="truncate text-[10px] uppercase tracking-wide text-faint">{p.label}</div>
            <div className="truncate font-mono text-xs text-muted tabular">
              {reading[p.key] !== undefined ? reading[p.key].toFixed(1) : "—"}
              <span className="text-faint">{p.unit}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-between px-4 pb-3 pt-1 text-[11px] text-faint">
        <span>Failure Probability</span>
        <span className="font-mono tabular text-muted">
          {prediction ? `${Math.round(prediction.failure_probability * 100)}%` : "—"}
        </span>
      </div>
    </Link>
  );
}
