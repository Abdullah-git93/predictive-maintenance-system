from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, Machine, Prediction
from app.schemas import PlantOverviewOut
from app.simulation.engine import engine

router = APIRouter(prefix="/api/plant", tags=["plant"])


@router.get("/overview", response_model=PlantOverviewOut)
def get_overview(db: Session = Depends(get_db)):
    machines = db.query(Machine).all()
    total = len(machines)

    latest_by_machine: dict[str, Prediction] = {}
    for m in machines:
        pred = (
            db.query(Prediction)
            .filter(Prediction.machine_id == m.id)
            .order_by(Prediction.timestamp.desc())
            .first()
        )
        if pred:
            latest_by_machine[m.id] = pred

    if latest_by_machine:
        health_scores = [p.health_score for p in latest_by_machine.values()]
        failure_probs = [p.failure_probability for p in latest_by_machine.values()]
        plant_health_index = sum(health_scores) / len(health_scores)
        overall_reliability = 100 * (1 - sum(failure_probs) / len(failure_probs))
        critical_count = sum(1 for p in latest_by_machine.values() if p.risk_level == "critical")
        non_critical = sum(1 for p in latest_by_machine.values() if p.risk_level != "critical")
        equipment_availability = 100 * non_critical / total if total else 100.0
    else:
        plant_health_index = 100.0
        overall_reliability = 100.0
        critical_count = 0
        equipment_availability = 100.0

    active_alerts = db.query(Alert).filter(Alert.resolved.is_(False)).count()

    return PlantOverviewOut(
        plant_health_index=round(plant_health_index, 1),
        active_alerts=active_alerts,
        equipment_availability=round(equipment_availability, 1),
        overall_reliability=round(overall_reliability, 1),
        critical_machine_count=critical_count,
        total_machines=total,
        simulation_running=engine.running,
    )
