import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useEquipmentMeta } from "../context/EquipmentMetaContext";
import { useLiveData } from "../context/LiveDataContext";
import type { MachineSummary } from "../types";

type Severity = "developing" | "severe";

export default function AdminPage() {
  const [machines, setMachines] = useState<MachineSummary[]>([]);
  const [simRunning, setSimRunning] = useState<boolean | null>(null);
  const [selectedFailure, setSelectedFailure] = useState<Record<string, string>>({});
  const [selectedSeverity, setSelectedSeverity] = useState<Record<string, Severity>>({});
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const { byType } = useEquipmentMeta();
  const { tickMachines } = useLiveData();

  useEffect(() => {
    api.getMachines().then(setMachines);
    api.getSimulationStatus().then((s) => setSimRunning(s.running));
  }, []);

  async function toggleSimulation() {
    if (simRunning === null) return;
    setBusyAction("global");
    try {
      const res = simRunning ? await api.stopSimulation() : await api.startSimulation();
      setSimRunning(res.running);
    } finally {
      setBusyAction(null);
    }
  }

  async function handleInject(machineId: string) {
    const failureType = selectedFailure[machineId];
    if (!failureType) return;
    setBusyAction(`${machineId}-inject`);
    try {
      await api.injectFault(machineId, failureType, selectedSeverity[machineId] ?? "developing");
    } finally {
      setBusyAction(null);
    }
  }

  async function handleRestore(machineId: string) {
    setBusyAction(`${machineId}-restore`);
    try {
      await api.restoreMachine(machineId);
    } finally {
      setBusyAction(null);
    }
  }

  async function handleReset(machineId: string) {
    setBusyAction(`${machineId}-reset`);
    try {
      await api.resetMachine(machineId);
    } finally {
      setBusyAction(null);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-steel bg-panel/60 p-5 shadow-panel sm:flex-row sm:items-center">
        <div>
          <h2 className="font-display text-lg font-semibold text-ink">Simulation Control</h2>
          <p className="mt-1 text-sm text-faint">Presenter controls for the sensor simulation engine.</p>
        </div>
        <button
          onClick={toggleSimulation}
          disabled={simRunning === null || busyAction === "global"}
          className={`rounded-lg px-4 py-2 text-sm font-medium transition disabled:opacity-40 ${
            simRunning ? "bg-critical/15 text-critical" : "bg-excellent/15 text-excellent"
          }`}
        >
          {simRunning === null ? "Loading..." : simRunning ? "Stop Simulation" : "Start Simulation"}
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {machines.map((m) => {
          const meta = byType[m.equipment_type];
          const live = tickMachines[m.id];
          const mode = live?.sim_mode ?? "normal";
          const failureOptions = meta?.failure_types ?? [];

          return (
            <div key={m.id} className="rounded-xl border border-steel bg-panel p-5">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-display text-sm font-semibold text-ink">{m.name}</div>
                  <div className="text-[11px] uppercase tracking-wide text-faint">
                    {meta?.label ?? m.equipment_type}
                  </div>
                </div>
                {mode !== "normal" && (
                  <span className="rounded-full bg-panel2 px-2.5 py-1 font-mono text-[11px] text-datablue">
                    {mode === "developing" ? "Developing" : "Restoring"}
                  </span>
                )}
              </div>

              <div className="mt-4 flex flex-col gap-2 sm:flex-row">
                <select
                  value={selectedFailure[m.id] ?? ""}
                  onChange={(e) => setSelectedFailure((prev) => ({ ...prev, [m.id]: e.target.value }))}
                  className="flex-1 rounded-lg border border-steel bg-panel2 px-3 py-2 text-sm text-ink"
                >
                  <option value="">Select failure type...</option>
                  {failureOptions.map((f) => (
                    <option key={f} value={f}>
                      {f}
                    </option>
                  ))}
                </select>
                <select
                  value={selectedSeverity[m.id] ?? "developing"}
                  onChange={(e) =>
                    setSelectedSeverity((prev) => ({ ...prev, [m.id]: e.target.value as Severity }))
                  }
                  className="rounded-lg border border-steel bg-panel2 px-3 py-2 text-sm text-ink"
                >
                  <option value="developing">Developing</option>
                  <option value="severe">Severe</option>
                </select>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  onClick={() => handleInject(m.id)}
                  disabled={!selectedFailure[m.id] || busyAction === `${m.id}-inject`}
                  className="rounded-lg bg-warning/15 px-3 py-1.5 text-xs font-medium text-warning transition disabled:opacity-40"
                >
                  Inject Fault
                </button>
                <button
                  onClick={() => handleRestore(m.id)}
                  disabled={busyAction === `${m.id}-restore`}
                  className="rounded-lg bg-datablue/15 px-3 py-1.5 text-xs font-medium text-datablue transition disabled:opacity-40"
                >
                  Restore Normal
                </button>
                <button
                  onClick={() => handleReset(m.id)}
                  disabled={busyAction === `${m.id}-reset`}
                  className="rounded-lg bg-panel2 px-3 py-1.5 text-xs font-medium text-muted transition hover:text-ink disabled:opacity-40"
                >
                  Reset Machine
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
