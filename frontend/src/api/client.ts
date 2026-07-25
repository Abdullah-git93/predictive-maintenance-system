import type {
  Alert,
  EquipmentTypeInfo,
  MachineDetail,
  MachineSummary,
  MaintenanceLog,
  PlantOverview,
} from "../types";

export const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
export const WS_URL = import.meta.env.VITE_WS_URL || "ws://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore parse failure, fall back to statusText */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  getMachines: () => request<MachineSummary[]>("/api/machines"),

  getMachine: (id: string, limit = 300) =>
    request<MachineDetail>(`/api/machines/${id}?limit=${limit}`),

  getEquipmentTypes: () => request<EquipmentTypeInfo[]>("/api/machines/equipment-types"),

  getOverview: () => request<PlantOverview>("/api/plant/overview"),

  getAlerts: (params?: { resolved?: boolean; severity?: string; machine_id?: string }) => {
    const qs = new URLSearchParams();
    if (params?.resolved !== undefined) qs.set("resolved", String(params.resolved));
    if (params?.severity) qs.set("severity", params.severity);
    if (params?.machine_id) qs.set("machine_id", params.machine_id);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request<Alert[]>(`/api/alerts${suffix}`);
  },

  resolveAlert: (id: string) => request<Alert>(`/api/alerts/${id}/resolve`, { method: "POST" }),

  getMaintenanceLogs: (machineId: string) =>
    request<MaintenanceLog[]>(`/api/machines/${machineId}/maintenance-logs`),

  addMaintenanceLog: (machineId: string, action: string, performedBy: string) =>
    request<MaintenanceLog>(`/api/machines/${machineId}/maintenance-logs`, {
      method: "POST",
      body: JSON.stringify({ action, performed_by: performedBy }),
    }),

  getSimulationStatus: () => request<{ running: boolean }>("/api/admin/simulation/status"),

  startSimulation: () => request<{ running: boolean }>("/api/admin/simulation/start", { method: "POST" }),

  stopSimulation: () => request<{ running: boolean }>("/api/admin/simulation/stop", { method: "POST" }),

  resetMachine: (id: string) => request(`/api/admin/machines/${id}/reset`, { method: "POST" }),

  injectFault: (id: string, failureType: string, severity: "developing" | "severe") =>
    request(`/api/admin/machines/${id}/inject-fault`, {
      method: "POST",
      body: JSON.stringify({ failure_type: failureType, severity }),
    }),

  restoreMachine: (id: string) => request(`/api/admin/machines/${id}/restore`, { method: "POST" }),
};
