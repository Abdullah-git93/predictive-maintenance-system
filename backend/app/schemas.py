"""Pydantic schemas — the API's public contract."""
from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timestamp: dt.datetime
    health_score: float
    risk_level: str
    failure_probability: float
    predicted_failure_type: str | None
    confidence: float
    estimated_time_to_failure: str | None
    recommendation: str
    model_type: str


class ReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timestamp: dt.datetime
    payload: dict[str, Any]


class MachineSummaryOut(BaseModel):
    """Used in the dashboard grid — machine + its latest reading/prediction."""

    id: str
    name: str
    equipment_type: str
    status: str
    latest_reading: ReadingOut | None
    latest_prediction: PredictionOut | None
    health_trend: list[float]  # last N health scores, oldest -> newest


class MachineDetailOut(BaseModel):
    id: str
    name: str
    equipment_type: str
    status: str
    sim_state: dict[str, Any]
    latest_reading: ReadingOut | None
    latest_prediction: PredictionOut | None
    reading_history: list[ReadingOut]
    prediction_history: list[PredictionOut]


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    machine_id: str
    machine_name: str
    equipment_type: str
    severity: str
    predicted_failure_type: str | None
    message: str
    recommendation: str
    created_at: dt.datetime
    resolved: bool
    resolved_at: dt.datetime | None


class MaintenanceLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    machine_id: str
    action: str
    performed_by: str
    created_at: dt.datetime
    related_alert_id: str | None


class MaintenanceLogIn(BaseModel):
    action: str
    performed_by: str = "Engineer"


class PlantOverviewOut(BaseModel):
    plant_health_index: float
    active_alerts: int
    equipment_availability: float
    overall_reliability: float
    critical_machine_count: int
    total_machines: int
    simulation_running: bool


class InjectFaultIn(BaseModel):
    failure_type: str
    severity: Literal["developing", "severe"] = "developing"


class SimulationStatusOut(BaseModel):
    running: bool


class EquipmentTypeOut(BaseModel):
    equipment_type: str
    label: str
    monitored_parameters: list[str]
    failure_types: list[str]
