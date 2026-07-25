import type { ReactNode } from "react";
import { Activity, Gauge as GaugeIcon, ShieldCheck, TriangleAlert } from "lucide-react";
import HealthGauge from "./HealthGauge";
import type { PlantOverview as PlantOverviewType } from "../types";
import { RISK_HEX } from "../utils/health";

function colorForScore(score: number): string {
  if (score >= 90) return RISK_HEX.excellent;
  if (score >= 75) return RISK_HEX.healthy;
  if (score >= 50) return RISK_HEX.monitor;
  if (score >= 25) return RISK_HEX.warning;
  return RISK_HEX.critical;
}

function StatTile({
  icon,
  label,
  value,
  accent,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  accent?: string;
}) {
  return (
    <div className="min-w-[140px] flex-1 rounded-xl border border-steel bg-panel px-4 py-3.5 shadow-panel">
      <div className="flex items-center gap-1.5 text-xs uppercase tracking-wide text-muted">
        {icon}
        {label}
      </div>
      <div className="mt-1.5 font-mono text-2xl font-semibold tabular" style={{ color: accent ?? "#E6EDF5" }}>
        {value}
      </div>
    </div>
  );
}

export default function PlantOverview({ overview }: { overview: PlantOverviewType }) {
  return (
    <div className="flex flex-col gap-5 rounded-2xl border border-steel bg-panel/60 p-5 shadow-panel md:flex-row md:items-center">
      <div className="flex justify-center md:justify-start">
        <HealthGauge
          value={overview.plant_health_index}
          color={colorForScore(overview.plant_health_index)}
          size={172}
        />
      </div>
      <div className="grid flex-1 grid-cols-2 gap-3 lg:grid-cols-4">
        <StatTile
          icon={<TriangleAlert size={14} />}
          label="Active Alerts"
          value={String(overview.active_alerts)}
          accent={overview.active_alerts > 0 ? RISK_HEX.warning : undefined}
        />
        <StatTile
          icon={<ShieldCheck size={14} />}
          label="Availability"
          value={`${overview.equipment_availability.toFixed(0)}%`}
        />
        <StatTile
          icon={<Activity size={14} />}
          label="Reliability"
          value={`${overview.overall_reliability.toFixed(0)}%`}
        />
        <StatTile
          icon={<GaugeIcon size={14} />}
          label="Critical Machines"
          value={String(overview.critical_machine_count)}
          accent={overview.critical_machine_count > 0 ? RISK_HEX.critical : undefined}
        />
      </div>
    </div>
  );
}
