export type RiskLevel = "excellent" | "healthy" | "monitor" | "warning" | "critical";
export type ModelType = "ml" | "heuristic";
export type SimMode = "normal" | "developing" | "restoring";

export interface Reading {
  timestamp: string;
  payload: Record<string, number>;
}

export interface Prediction {
  timestamp: string;
  health_score: number;
  risk_level: RiskLevel;
  failure_probability: number;
  predicted_failure_type: string | null;
  confidence: number;
  estimated_time_to_failure: string | null;
  recommendation: string;
  model_type: ModelType;
}

export interface MachineSummary {
  id: string;
  name: string;
  equipment_type: string;
  status: string;
  latest_reading: Reading | null;
  latest_prediction: Prediction | null;
  health_trend: number[];
}

export interface SimState {
  mode: SimMode;
  failure_type: string | null;
  progress: number;
  values: Record<string, number>;
}

export interface MachineDetail {
  id: string;
  name: string;
  equipment_type: string;
  status: string;
  sim_state: SimState;
  latest_reading: Reading | null;
  latest_prediction: Prediction | null;
  reading_history: Reading[];
  prediction_history: Prediction[];
}

export interface Alert {
  id: string;
  machine_id: string;
  machine_name: string;
  equipment_type: string;
  severity: "warning" | "critical";
  predicted_failure_type: string | null;
  message: string;
  recommendation: string;
  created_at: string;
  resolved: boolean;
  resolved_at: string | null;
}

export interface MaintenanceLog {
  id: string;
  machine_id: string;
  action: string;
  performed_by: string;
  created_at: string;
  related_alert_id: string | null;
}

export interface PlantOverview {
  plant_health_index: number;
  active_alerts: number;
  equipment_availability: number;
  overall_reliability: number;
  critical_machine_count: number;
  total_machines: number;
  simulation_running: boolean;
}

export interface EquipmentParameter {
  key: string;
  label: string;
  unit: string;
}

export interface EquipmentTypeInfo {
  equipment_type: string;
  label: string;
  ml_backed: boolean;
  parameters: EquipmentParameter[];
  failure_types: string[];
}

export interface TickMessage {
  type: "tick";
  timestamp: string;
  machines: {
    machine_id: string;
    name: string;
    equipment_type: string;
    status: string;
    sim_mode: SimMode;
    reading: Record<string, number>;
    prediction: Prediction;
  }[];
  new_alerts: Alert[];
}
