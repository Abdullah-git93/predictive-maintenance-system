import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import { WS_URL } from "../api/client";
import type { Alert, Prediction, SimMode, TickMessage } from "../types";

export interface TickMachineData {
  machine_id: string;
  name: string;
  equipment_type: string;
  status: string;
  sim_mode: SimMode;
  reading: Record<string, number>;
  prediction: Prediction;
}

interface LiveDataValue {
  connected: boolean;
  tickMachines: Record<string, TickMachineData>;
  lastTickAt: string | null;
  recentAlerts: Alert[];
}

const LiveDataContext = createContext<LiveDataValue>({
  connected: false,
  tickMachines: {},
  lastTickAt: null,
  recentAlerts: [],
});

export function useLiveData() {
  return useContext(LiveDataContext);
}

const RECONNECT_DELAY_MS = 2500;

export function LiveDataProvider({ children }: { children: React.ReactNode }) {
  const [connected, setConnected] = useState(false);
  const [tickMachines, setTickMachines] = useState<Record<string, TickMachineData>>({});
  const [lastTickAt, setLastTickAt] = useState<string | null>(null);
  const [recentAlerts, setRecentAlerts] = useState<Alert[]>([]);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    return () => {
      mountedRef.current = false;
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current);
      wsRef.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function connect() {
    const ws = new WebSocket(`${WS_URL}/ws/live`);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!mountedRef.current) return;
      setConnected(true);
    };

    ws.onmessage = (event) => {
      if (!mountedRef.current) return;
      let data: TickMessage;
      try {
        data = JSON.parse(event.data);
      } catch {
        return;
      }
      if (data.type !== "tick") return;

      setLastTickAt(data.timestamp);
      setTickMachines((prev) => {
        const next = { ...prev };
        for (const m of data.machines) next[m.machine_id] = m;
        return next;
      });
      if (data.new_alerts?.length) {
        setRecentAlerts((prev) => [...data.new_alerts, ...prev].slice(0, 20));
      }
    };

    ws.onclose = () => {
      if (!mountedRef.current) return;
      setConnected(false);
      reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY_MS);
    };

    ws.onerror = () => {
      ws.close();
    };
  }

  return (
    <LiveDataContext.Provider value={{ connected, tickMachines, lastTickAt, recentAlerts }}>
      {children}
    </LiveDataContext.Provider>
  );
}
