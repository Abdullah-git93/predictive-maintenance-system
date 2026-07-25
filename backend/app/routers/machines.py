from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Machine, MaintenanceLog, Prediction, SensorReading
from app.schemas import (
    MachineDetailOut,
    MachineSummaryOut,
    MaintenanceLogIn,
    MaintenanceLogOut,
    PredictionOut,
    ReadingOut,
)
from app.simulation.profiles import EQUIPMENT_PROFILES

router = APIRouter(prefix="/api/machines", tags=["machines"])

TREND_POINTS = 30
DEFAULT_HISTORY_LIMIT = 200
MAX_HISTORY_LIMIT = 1000


def _reading_out(reading: SensorReading | None) -> ReadingOut | None:
    return ReadingOut.model_validate(reading) if reading else None


def _prediction_out(prediction: Prediction | None) -> PredictionOut | None:
    return PredictionOut.model_validate(prediction) if prediction else None


def _latest_reading(db: Session, machine_id: str) -> SensorReading | None:
    return (
        db.query(SensorReading)
        .filter(SensorReading.machine_id == machine_id)
        .order_by(desc(SensorReading.timestamp))
        .first()
    )


def _latest_prediction(db: Session, machine_id: str) -> Prediction | None:
    return (
        db.query(Prediction)
        .filter(Prediction.machine_id == machine_id)
        .order_by(desc(Prediction.timestamp))
        .first()
    )


def _health_trend(db: Session, machine_id: str, n: int = TREND_POINTS) -> list[float]:
    rows = (
        db.query(Prediction.health_score)
        .filter(Prediction.machine_id == machine_id)
        .order_by(desc(Prediction.timestamp))
        .limit(n)
        .all()
    )
    return [row[0] for row in reversed(rows)]


@router.get("", response_model=list[MachineSummaryOut])
def list_machines(db: Session = Depends(get_db)):
    machines = db.query(Machine).order_by(Machine.equipment_type, Machine.name).all()
    return [
        MachineSummaryOut(
            id=m.id,
            name=m.name,
            equipment_type=m.equipment_type,
            status=m.status,
            latest_reading=_reading_out(_latest_reading(db, m.id)),
            latest_prediction=_prediction_out(_latest_prediction(db, m.id)),
            health_trend=_health_trend(db, m.id),
        )
        for m in machines
    ]


@router.get("/equipment-types")
def list_equipment_types():
    return [
        {
            "equipment_type": key,
            "label": profile.label,
            "ml_backed": profile.ml_backed,
            "parameters": [
                {"key": p.key, "label": p.label, "unit": p.unit} for p in profile.parameters.values()
            ],
            "failure_types": profile.failure_names,
        }
        for key, profile in EQUIPMENT_PROFILES.items()
    ]


@router.get("/{machine_id}", response_model=MachineDetailOut)
def get_machine(
    machine_id: str,
    limit: int = Query(DEFAULT_HISTORY_LIMIT, le=MAX_HISTORY_LIMIT),
    db: Session = Depends(get_db),
):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")

    readings = (
        db.query(SensorReading)
        .filter(SensorReading.machine_id == machine_id)
        .order_by(desc(SensorReading.timestamp))
        .limit(limit)
        .all()
    )
    predictions = (
        db.query(Prediction)
        .filter(Prediction.machine_id == machine_id)
        .order_by(desc(Prediction.timestamp))
        .limit(limit)
        .all()
    )

    return MachineDetailOut(
        id=machine.id,
        name=machine.name,
        equipment_type=machine.equipment_type,
        status=machine.status,
        sim_state=machine.sim_state or {},
        latest_reading=_reading_out(readings[0] if readings else None),
        latest_prediction=_prediction_out(predictions[0] if predictions else None),
        reading_history=[_reading_out(r) for r in reversed(readings)],
        prediction_history=[_prediction_out(p) for p in reversed(predictions)],
    )


@router.get("/{machine_id}/maintenance-logs", response_model=list[MaintenanceLogOut])
def list_maintenance_logs(machine_id: str, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    return (
        db.query(MaintenanceLog)
        .filter(MaintenanceLog.machine_id == machine_id)
        .order_by(desc(MaintenanceLog.created_at))
        .all()
    )


@router.post("/{machine_id}/maintenance-logs", response_model=MaintenanceLogOut, status_code=201)
def add_maintenance_log(machine_id: str, payload: MaintenanceLogIn, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    log = MaintenanceLog(machine_id=machine_id, action=payload.action, performed_by=payload.performed_by)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
