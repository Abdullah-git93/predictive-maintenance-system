from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, session_scope
from app.ml.prediction_engine import model_available
from app.routers import admin, alerts, machines, plant, ws
from app.seed import seed_if_empty
from app.simulation.engine import engine
from app.simulation.profiles import EQUIPMENT_PROFILES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cemguard")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()

    with session_scope() as db:
        seed_if_empty(db)

    # Auto-train any ML-backed equipment missing its model file, so the
    # app still works out of the box even if models_store/ was cleared.
    missing = [key for key, p in EQUIPMENT_PROFILES.items() if p.ml_backed and not model_available(key)]
    if missing:
        from app.ml.train import train_equipment

        for key in missing:
            logger.info("No trained model found for %s — training now...", key)
            train_equipment(key)

    if settings.AUTO_START_SIMULATION:
        await engine.start()

    yield

    await engine.stop()


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(machines.router)
app.include_router(alerts.router)
app.include_router(admin.router)
app.include_router(plant.router)
app.include_router(ws.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}


@app.get("/")
def root():
    return {"message": f"{settings.APP_NAME} backend is running.", "docs": "/docs"}
