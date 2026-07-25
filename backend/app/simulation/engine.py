"""
Sensor Simulation Engine.

Generates a realistic reading for every machine on each tick: a gentle,
mean-reverting random walk around the nominal operating point in normal
mode, or a multi-tick ramp toward a chosen failure signature once a fault
is injected (mirroring the spec's own example: 72°C -> 82°C -> 92°C ->
104°C rather than an instant jump).

Swapping this for real PLC/SCADA input later means replacing `_tick()`'s
reading source — everything downstream (prediction engine, alerts,
websocket broadcast) stays the same.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import logging
import random

from app.config import settings
from app.database import session_scope
from app.ml.prediction_engine import predict
from app.models import Alert, MaintenanceLog, Machine, Prediction, SensorReading
from app.simulation.profiles import EquipmentProfile, get_profile
from app.ws_manager import manager

logger = logging.getLogger("cemguard.simulation")

RAMP_TICKS = {"developing": 90, "severe": 12}  # ticks to fully develop a fault
RESTORE_STEP = 1 / 10     # restoring to normal takes ~10 ticks
PULL_RESTORING = 0.30
PULL_NORMAL = 0.10        # mean-reversion strength during normal operation
OVERSHOOT = 1.15          # how far past the "critical" threshold a full-blown fault sits


def nominal_values(profile: EquipmentProfile) -> dict[str, float]:
    return {key: p.nominal for key, p in profile.parameters.items()}


def fresh_sim_state(profile: EquipmentProfile) -> dict:
    return {"mode": "normal", "failure_type": None, "progress": 0.0, "values": nominal_values(profile)}


def step_machine(profile: EquipmentProfile, sim_state: dict) -> dict:
    """Advance one tick of sensor simulation for a single machine."""
    mode = sim_state.get("mode", "normal")
    failure_type = sim_state.get("failure_type")
    progress = float(sim_state.get("progress", 0.0))
    ramp_step = float(sim_state.get("ramp_step") or 1 / RAMP_TICKS["developing"])
    values = dict(sim_state.get("values") or nominal_values(profile))
    new_values: dict[str, float] = {}

    if mode == "developing" and failure_type and failure_type in profile.failure_types:
        ft = profile.failure_types[failure_type]
        progress = min(1.0, progress + ramp_step)
        for key, param in profile.parameters.items():
            bias = ft.ramp_bias.get(key)
            if bias:
                # Linear ramp from nominal to the fault's target, paced purely
                # by `progress` — a steady, watchable climb rather than a
                # fast-then-flat exponential curve that looked "instant".
                span = abs(param.crit - param.nominal)
                target = param.nominal + bias * span * OVERSHOOT
                base = param.nominal + (target - param.nominal) * progress
            else:
                base = values.get(key, param.nominal)
                base = base + (param.nominal - base) * PULL_NORMAL
            new_values[key] = base + random.gauss(0, param.noise)

    elif mode == "restoring":
        progress = max(0.0, progress - RESTORE_STEP)
        settled = True
        for key, param in profile.parameters.items():
            base = values.get(key, param.nominal)
            base = base + (param.nominal - base) * PULL_RESTORING
            if abs(base - param.nominal) > param.noise * 2.5:
                settled = False
            new_values[key] = base + random.gauss(0, param.noise)
        if progress <= 0.01 and settled:
            mode, failure_type, progress = "normal", None, 0.0

    else:
        mode = "normal"
        for key, param in profile.parameters.items():
            base = values.get(key, param.nominal)
            base = base + (param.nominal - base) * PULL_NORMAL
            new_values[key] = base + random.gauss(0, param.noise)

    return {
        "mode": mode,
        "failure_type": failure_type,
        "progress": round(progress, 4),
        "ramp_step": ramp_step,
        "values": new_values,
    }


def inject_fault(profile: EquipmentProfile, sim_state: dict, failure_type: str, severity: str) -> dict:
    if failure_type not in profile.failure_types:
        raise ValueError(f"Unknown failure type '{failure_type}' for {profile.label}")
    values = dict(sim_state.get("values") or nominal_values(profile))
    ramp_ticks = RAMP_TICKS.get(severity, RAMP_TICKS["developing"])
    return {
        "mode": "developing",
        "failure_type": failure_type,
        "progress": 0.0,
        "ramp_step": 1 / ramp_ticks,
        "values": values,
    }


def restore_normal(sim_state: dict) -> dict:
    values = dict(sim_state.get("values") or {})
    return {
        "mode": "restoring",
        "failure_type": sim_state.get("failure_type"),
        "progress": max(float(sim_state.get("progress", 1.0)), 0.3),
        "values": values,
    }


def reset_machine(profile: EquipmentProfile) -> dict:
    return fresh_sim_state(profile)


class SimulationEngine:
    """Owns the background asyncio loop that ticks every machine forward,
    persists the resulting reading + prediction, raises/resolves alerts,
    and broadcasts the update to every connected dashboard."""

    def __init__(self, tick_seconds: float = 3.0):
        self.tick_seconds = tick_seconds
        self._running = False
        self._task: asyncio.Task | None = None
        self._last_risk: dict[str, str] = {}

    @property
    def running(self) -> bool:
        return self._running

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())
        logger.info("Simulation engine started (tick=%ss)", self.tick_seconds)

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        logger.info("Simulation engine stopped")

    async def _loop(self) -> None:
        while self._running:
            try:
                payload = self._tick()
                if payload:
                    await manager.broadcast(payload)
            except Exception:  # pragma: no cover - defensive, keeps the loop alive
                logger.exception("Simulation tick failed")
            await asyncio.sleep(self.tick_seconds)

    def _tick(self) -> dict | None:
        machines_payload: list[dict] = []
        alert_dicts: list[dict] = []

        with session_scope() as db:
            machines = db.query(Machine).filter(Machine.status == "running").all()
            if not machines:
                return None

            for machine in machines:
                profile = get_profile(machine.equipment_type)
                new_state = step_machine(profile, machine.sim_state or fresh_sim_state(profile))
                machine.sim_state = new_state

                reading_payload = {k: round(v, 2) for k, v in new_state["values"].items()}
                db.add(SensorReading(machine_id=machine.id, payload=reading_payload))

                pred = predict(machine.equipment_type, reading_payload)
                db.add(Prediction(machine_id=machine.id, **pred))

                alert = self._handle_alert(db, machine, pred)
                if alert is not None:
                    db.flush()
                    alert_dicts.append(
                        {
                            "id": alert.id,
                            "machine_id": alert.machine_id,
                            "machine_name": machine.name,
                            "severity": alert.severity,
                            "predicted_failure_type": alert.predicted_failure_type,
                            "message": alert.message,
                            "recommendation": alert.recommendation,
                            "created_at": alert.created_at.isoformat(),
                        }
                    )

                machines_payload.append(
                    {
                        "machine_id": machine.id,
                        "name": machine.name,
                        "equipment_type": machine.equipment_type,
                        "status": machine.status,
                        "sim_mode": new_state["mode"],
                        "reading": reading_payload,
                        "prediction": pred,
                    }
                )
            db.flush()

        return {
            "type": "tick",
            "timestamp": dt.datetime.utcnow().isoformat(),
            "machines": machines_payload,
            "new_alerts": alert_dicts,
        }

    def _handle_alert(self, db, machine: Machine, pred: dict) -> Alert | None:
        current = pred["risk_level"]
        self._last_risk[machine.id] = current
        is_bad = current in ("warning", "critical")

        existing = (
            db.query(Alert)
            .filter(Alert.machine_id == machine.id, Alert.resolved.is_(False))
            .order_by(Alert.created_at.desc())
            .first()
        )

        if is_bad:
            needs_new = (
                existing is None
                or existing.severity != current
                or existing.predicted_failure_type != pred["predicted_failure_type"]
            )
            if not needs_new:
                return None
            if existing is not None:
                existing.resolved = True
                existing.resolved_at = dt.datetime.utcnow()
            alert = Alert(
                machine_id=machine.id,
                severity=current,
                predicted_failure_type=pred["predicted_failure_type"],
                message=(
                    f"{machine.name} health score at {pred['health_score']:.0f} "
                    f"({pred['predicted_failure_type'] or 'condition developing'})."
                ),
                recommendation=pred["recommendation"],
            )
            db.add(alert)
            return alert

        if existing is not None:
            existing.resolved = True
            existing.resolved_at = dt.datetime.utcnow()
            db.add(
                MaintenanceLog(
                    machine_id=machine.id,
                    action=(
                        f"Auto-resolved: health recovered above threshold "
                        f"(was {existing.severity}, "
                        f"{existing.predicted_failure_type or 'general condition'})."
                    ),
                    performed_by="System",
                    related_alert_id=existing.id,
                )
            )
        return None


engine = SimulationEngine(tick_seconds=settings.SIMULATION_TICK_SECONDS)