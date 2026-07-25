import type { RiskLevel } from "../types";
import { RISK_LABEL, isCritical, riskBgClass, riskSoftBgClass, riskTextClass } from "../utils/health";

export default function StatusBadge({
  risk,
  size = "md",
}: {
  risk: RiskLevel;
  size?: "sm" | "md";
}) {
  const padding = size === "sm" ? "px-2 py-0.5 text-[10px]" : "px-2.5 py-1 text-xs";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-mono font-medium uppercase tracking-wide ${padding} ${riskSoftBgClass(
        risk
      )} ${riskTextClass(risk)}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${riskBgClass(risk)} ${
          isCritical(risk) ? "animate-pulseGlow" : ""
        }`}
      />
      {RISK_LABEL[risk]}
    </span>
  );
}
