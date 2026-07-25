from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, Machine
from app.schemas import AlertOut

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


def _to_out(alert: Alert, machine: Machine) -> AlertOut:
    return AlertOut(
        id=alert.id,
        machine_id=alert.machine_id,
        machine_name=machine.name,
        equipment_type=machine.equipment_type,
        severity=alert.severity,
        predicted_failure_type=alert.predicted_failure_type,
        message=alert.message,
        recommendation=alert.recommendation,
        created_at=alert.created_at,
        resolved=alert.resolved,
        resolved_at=alert.resolved_at,
    )


@router.get("", response_model=list[AlertOut])
def list_alerts(
    severity: str | None = Query(None, description="warning | critical"),
    resolved: bool | None = Query(None),
    machine_id: str | None = Query(None),
    limit: int = Query(200, le=1000),
    db: Session = Depends(get_db),
):
    q = db.query(Alert, Machine).join(Machine, Alert.machine_id == Machine.id)
    if severity:
        q = q.filter(Alert.severity == severity)
    if resolved is not None:
        q = q.filter(Alert.resolved == resolved)
    if machine_id:
        q = q.filter(Alert.machine_id == machine_id)
    rows = q.order_by(desc(Alert.created_at)).limit(limit).all()
    return [_to_out(alert, machine) for alert, machine in rows]


@router.post("/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(alert_id: str, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    if not alert.resolved:
        alert.resolved = True
        alert.resolved_at = dt.datetime.utcnow()
        db.commit()
        db.refresh(alert)
    machine = db.get(Machine, alert.machine_id)
    return _to_out(alert, machine)
