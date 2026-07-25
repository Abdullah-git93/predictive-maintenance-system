from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Machine
from app.schemas import InjectFaultIn, SimulationStatusOut
from app.simulation.engine import engine, fresh_sim_state, inject_fault, reset_machine, restore_normal
from app.simulation.profiles import get_profile

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/simulation/status", response_model=SimulationStatusOut)
def simulation_status():
    return SimulationStatusOut(running=engine.running)


@router.post("/simulation/start", response_model=SimulationStatusOut)
async def start_simulation():
    await engine.start()
    return SimulationStatusOut(running=engine.running)


@router.post("/simulation/stop", response_model=SimulationStatusOut)
async def stop_simulation():
    await engine.stop()
    return SimulationStatusOut(running=engine.running)


@router.post("/machines/{machine_id}/reset")
def reset_machine_endpoint(machine_id: str, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    profile = get_profile(machine.equipment_type)
    machine.sim_state = reset_machine(profile)
    db.commit()
    return {"machine_id": machine_id, "sim_state": machine.sim_state}


@router.post("/machines/{machine_id}/inject-fault")
def inject_fault_endpoint(machine_id: str, payload: InjectFaultIn, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    profile = get_profile(machine.equipment_type)
    if payload.failure_type not in profile.failure_types:
        raise HTTPException(
            status_code=400,
            detail=(
                f"'{payload.failure_type}' is not a valid failure type for {profile.label}. "
                f"Options: {', '.join(profile.failure_names)}"
            ),
        )
    current_state = machine.sim_state or fresh_sim_state(profile)
    machine.sim_state = inject_fault(profile, current_state, payload.failure_type, payload.severity)
    db.commit()
    return {"machine_id": machine_id, "sim_state": machine.sim_state}


@router.post("/machines/{machine_id}/restore")
def restore_machine_endpoint(machine_id: str, db: Session = Depends(get_db)):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="Machine not found")
    profile = get_profile(machine.equipment_type)
    current_state = machine.sim_state or fresh_sim_state(profile)
    machine.sim_state = restore_normal(current_state)
    db.commit()
    return {"machine_id": machine_id, "sim_state": machine.sim_state}
