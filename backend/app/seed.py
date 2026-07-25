"""Seeds the six default machines (one per equipment category) the first
time the app boots against an empty database, plus a couple of realistic
historical maintenance log entries so the Machine Details view isn't empty
on first run."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models import Machine, MaintenanceLog
from app.simulation.engine import fresh_sim_state
from app.simulation.profiles import DEFAULT_MACHINES, get_profile

_SAMPLE_HISTORY = [
    ("Routine bearing lubrication completed.", 30),
    ("Quarterly vibration analysis — all readings nominal.", 18),
    ("Replaced worn drive belt during scheduled stop.", 7),
]


def seed_if_empty(db: Session) -> None:
    if db.query(Machine).first() is not None:
        return

    for name, equipment_type in DEFAULT_MACHINES:
        profile = get_profile(equipment_type)
        machine = Machine(
            name=name,
            equipment_type=equipment_type,
            status="running",
            sim_state=fresh_sim_state(profile),
        )
        db.add(machine)
        db.flush()

        for action, days_ago in _SAMPLE_HISTORY:
            db.add(
                MaintenanceLog(
                    machine_id=machine.id,
                    action=action,
                    performed_by="Reliability Team",
                    created_at=dt.datetime.utcnow() - dt.timedelta(days=days_ago),
                )
            )

    db.commit()
