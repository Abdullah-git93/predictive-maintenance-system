"""
ORM models. Five tables, matching the spec 1:1:
  Machines, Sensor Readings, Predictions, Alerts, Maintenance Logs

Sensor payloads differ per equipment type (a Crusher and a Packing Machine
don't share fields), so `SensorReading.payload` is stored as JSON rather
than as twenty mostly-null columns. Everything else is typed normally.
"""
from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return uuid.uuid4().hex[:12]


def _now() -> dt.datetime:
    return dt.datetime.utcnow()


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, unique=True)
    equipment_type: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String, default="running")  # running | stopped
    # Free-form JSON blob the simulation engine uses to remember where a
    # machine currently sits (normal / developing fault / which parameter is
    # being ramped, etc). Keeping it on the row means state survives a
    # server restart instead of living only in a process-local dict.
    sim_state: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now)

    readings: Mapped[list["SensorReading"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    maintenance_logs: Mapped[list["MaintenanceLog"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now, index=True)
    payload: Mapped[dict] = mapped_column(JSON)  # e.g. {"bearing_temperature": 71.2, ...}

    machine: Mapped["Machine"] = relationship(back_populates="readings")


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    timestamp: Mapped[dt.datetime] = mapped_column(DateTime, default=_now, index=True)

    health_score: Mapped[float] = mapped_column(Float)
    risk_level: Mapped[str] = mapped_column(String)  # excellent|healthy|monitor|warning|critical
    failure_probability: Mapped[float] = mapped_column(Float)
    predicted_failure_type: Mapped[str | None] = mapped_column(String, nullable=True)
    confidence: Mapped[float] = mapped_column(Float)
    estimated_time_to_failure: Mapped[str | None] = mapped_column(String, nullable=True)
    recommendation: Mapped[str] = mapped_column(Text)
    model_type: Mapped[str] = mapped_column(String, default="heuristic")  # ml | heuristic

    machine: Mapped["Machine"] = relationship(back_populates="predictions")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    severity: Mapped[str] = mapped_column(String)  # warning | critical
    predicted_failure_type: Mapped[str | None] = mapped_column(String, nullable=True)
    message: Mapped[str] = mapped_column(Text)
    recommendation: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now, index=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    machine: Mapped["Machine"] = relationship(back_populates="alerts")


class MaintenanceLog(Base):
    __tablename__ = "maintenance_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    action: Mapped[str] = mapped_column(Text)
    performed_by: Mapped[str] = mapped_column(String, default="System")
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=_now, index=True)
    related_alert_id: Mapped[str | None] = mapped_column(String, nullable=True)

    machine: Mapped["Machine"] = relationship(back_populates="maintenance_logs")
