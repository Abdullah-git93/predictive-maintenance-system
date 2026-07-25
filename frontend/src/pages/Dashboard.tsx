import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useLiveData } from "../context/LiveDataContext";
import PlantOverview from "../components/PlantOverview";
import MachineCard from "../components/MachineCard";
import type { MachineSummary, PlantOverview as PlantOverviewType } from "../types";

const OVERVIEW_POLL_MS = 4000;
const TREND_MAX = 30;

export default function Dashboard() {
  const [machines, setMachines] = useState<MachineSummary[]>([]);
  const [overview, setOverview] = useState<PlantOverviewType | null>(null);
  const [trends, setTrends] = useState<Record<string, number[]>>({});
  const [loading, setLoading] = useState(true);
  const { tickMachines } = useLiveData();

  useEffect(() => {
    let cancelled = false;
    api.getMachines().then((data) => {
      if (cancelled) return;
      setMachines(data);
      const seeded: Record<string, number[]> = {};
      for (const m of data) seeded[m.id] = m.health_trend;
      setTrends(seeded);
      setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    function poll() {
      api
        .getOverview()
        .then((data) => !cancelled && setOverview(data))
        .catch(() => {});
    }
    poll();
    const id = setInterval(poll, OVERVIEW_POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  useEffect(() => {
    const ids = Object.keys(tickMachines);
    if (!ids.length) return;
    setTrends((prev) => {
      const next = { ...prev };
      for (const id of ids) {
        const score = tickMachines[id].prediction.health_score;
        const arr = next[id] ? [...next[id], score] : [score];
        next[id] = arr.slice(-TREND_MAX);
      }
      return next;
    });
  }, [tickMachines]);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center font-mono text-sm text-muted">
        Loading plant status...
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {overview && <PlantOverview overview={overview} />}

      <div>
        <h2 className="mb-3 font-display text-sm font-semibold uppercase tracking-wide text-muted">
          Equipment ({machines.length})
        </h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {machines.map((m) => {
            const live = tickMachines[m.id];
            return (
              <MachineCard
                key={m.id}
                machine={m}
                liveReading={live?.reading}
                livePrediction={live?.prediction}
                liveTrend={trends[m.id] ?? []}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}
