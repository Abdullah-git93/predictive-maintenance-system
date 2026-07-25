import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "../api/client";
import type { EquipmentTypeInfo } from "../types";

interface EquipmentMetaValue {
  byType: Record<string, EquipmentTypeInfo>;
  loading: boolean;
}

const EquipmentMetaContext = createContext<EquipmentMetaValue>({ byType: {}, loading: true });

export function useEquipmentMeta() {
  return useContext(EquipmentMetaContext);
}

export function EquipmentMetaProvider({ children }: { children: React.ReactNode }) {
  const [byType, setByType] = useState<Record<string, EquipmentTypeInfo>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    api
      .getEquipmentTypes()
      .then((types) => {
        if (cancelled) return;
        const map: Record<string, EquipmentTypeInfo> = {};
        for (const t of types) map[t.equipment_type] = t;
        setByType(map);
        setLoading(false);
      })
      .catch(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  return <EquipmentMetaContext.Provider value={{ byType, loading }}>{children}</EquipmentMetaContext.Provider>;
}
