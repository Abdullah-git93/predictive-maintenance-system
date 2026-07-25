import type { RiskLevel } from "../types";

export const RISK_LABEL: Record<RiskLevel, string> = {
  excellent: "Excellent",
  healthy: "Healthy",
  monitor: "Monitor",
  warning: "Warning",
  critical: "Critical",
};

export const RISK_HEX: Record<RiskLevel, string> = {
  excellent: "#2FE3A6",
  healthy: "#3DDC84",
  monitor: "#F5C542",
  warning: "#F5A623",
  critical: "#FF4D5E",
};

const TEXT_CLASS: Record<RiskLevel, string> = {
  excellent: "text-excellent",
  healthy: "text-healthy",
  monitor: "text-monitor",
  warning: "text-warning",
  critical: "text-critical",
};

const BG_CLASS: Record<RiskLevel, string> = {
  excellent: "bg-excellent",
  healthy: "bg-healthy",
  monitor: "bg-monitor",
  warning: "bg-warning",
  critical: "bg-critical",
};

const BORDER_CLASS: Record<RiskLevel, string> = {
  excellent: "border-excellent",
  healthy: "border-healthy",
  monitor: "border-monitor",
  warning: "border-warning",
  critical: "border-critical",
};

const SOFT_BG_CLASS: Record<RiskLevel, string> = {
  excellent: "bg-excellent/10",
  healthy: "bg-healthy/10",
  monitor: "bg-monitor/10",
  warning: "bg-warning/10",
  critical: "bg-critical/15",
};

export function riskTextClass(risk: RiskLevel): string {
  return TEXT_CLASS[risk] ?? "text-muted";
}

export function riskBgClass(risk: RiskLevel): string {
  return BG_CLASS[risk] ?? "bg-muted";
}

export function riskBorderClass(risk: RiskLevel): string {
  return BORDER_CLASS[risk] ?? "border-steel";
}

export function riskSoftBgClass(risk: RiskLevel): string {
  return SOFT_BG_CLASS[risk] ?? "bg-steel/40";
}

export function isCritical(risk: RiskLevel): boolean {
  return risk === "critical";
}

export function formatParamLabel(key: string): string {
  return key
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function formatTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function formatDateTime(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function timeAgo(iso: string): string {
  const seconds = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 5) return "just now";
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}
