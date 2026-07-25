"""
Prediction Engine.

Not itself an AI model — this is the backend logic that:
  1. identifies the equipment type,
  2. routes to the correct model (trained ML for Crusher/Rotary Kiln,
     rule-based heuristic scorer for the other four),
  3. computes the Health Score + Risk Level,
  4. and generates a maintenance recommendation.

Both branches return an identical dict shape so callers never need an
if/else on which one ran.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np

from app.simulation.profiles import EquipmentProfile, Parameter, get_profile, risk_level_for

MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models_store"

_URGENCY_PHRASES = {
    "hours": ["2-6 hours", "4-10 hours", "6-12 hours"],
    "day": ["12-24 hours", "1-2 days"],
    "week": ["3-7 days", "1-2 weeks"],
}

# Only successful loads are cached. A missing file must NOT be cached,
# otherwise auto-training a model after startup (see main.py's lifespan)
# would never be picked up — the cache would keep insisting the file
# still doesn't exist.
_model_cache: dict[str, dict] = {}


def _load_model_bundle(equipment_type: str):
    if equipment_type in _model_cache:
        return _model_cache[equipment_type]
    path = MODELS_DIR / f"{equipment_type}.joblib"
    if not path.exists():
        return None
    bundle = joblib.load(path)
    _model_cache[equipment_type] = bundle
    return bundle


def model_available(equipment_type: str) -> bool:
    return _load_model_bundle(equipment_type) is not None


def _estimate_ttf(urgency: str | None, severity: float) -> str | None:
    if not urgency:
        return None
    options = _URGENCY_PHRASES[urgency]
    idx = 0 if severity >= 1.0 else min(len(options) - 1, 1)
    return options[idx]


def _recommendation_for(profile: EquipmentProfile, failure_type: str | None, risk_level: str):
    if failure_type and failure_type in profile.failure_types:
        ft = profile.failure_types[failure_type]
        return " ".join(ft.recommendation), ft.urgency
    if risk_level == "monitor":
        return "No dominant fault signature yet. Continue monitoring and schedule a routine inspection.", None
    return "All monitored parameters within normal range. No action needed.", None


def _predict_ml(profile: EquipmentProfile, reading: dict) -> dict:
    bundle = _load_model_bundle(profile.key)
    feature_order: list[str] = bundle["feature_order"]
    X = np.array([[reading.get(k, profile.parameters[k].nominal) for k in feature_order]])

    regressor = bundle["regressor"]
    classifier = bundle["classifier"]

    health_score = float(np.clip(regressor.predict(X)[0], 0, 100))
    probs = classifier.predict_proba(X)[0]
    classes = list(classifier.classes_)
    top_idx = int(np.argmax(probs))
    predicted_label = classes[top_idx]
    top_prob = float(probs[top_idx])

    if "Normal" in classes:
        p_normal = float(probs[classes.index("Normal")])
    else:
        p_normal = 1 - top_prob
    failure_probability = float(np.clip(1 - p_normal, 0, 1))
    failure_type = None if predicted_label == "Normal" else predicted_label

    risk_level = risk_level_for(health_score)
    recommendation, urgency = _recommendation_for(profile, failure_type, risk_level)
    est_ttf = _estimate_ttf(urgency, 1.0 - health_score / 100) if failure_type else None

    return {
        "health_score": round(health_score, 1),
        "risk_level": risk_level,
        "failure_probability": round(failure_probability, 3),
        "predicted_failure_type": failure_type,
        "confidence": round(top_prob, 3),
        "estimated_time_to_failure": est_ttf,
        "recommendation": recommendation,
        "model_type": "ml",
    }


def _severity(value: float, param: Parameter) -> float:
    if param.direction == "high_bad":
        if value <= param.nominal:
            return 0.0
        return max(0.0, (value - param.nominal) / (param.crit - param.nominal))
    if param.direction == "low_bad":
        if value >= param.nominal:
            return 0.0
        return max(0.0, (param.nominal - value) / (param.nominal - param.crit))
    span = abs(param.crit - param.nominal)
    return abs(value - param.nominal) / span if span else 0.0


def _predict_heuristic(profile: EquipmentProfile, reading: dict) -> dict:
    severities = {
        key: _severity(reading.get(key, param.nominal), param)
        for key, param in profile.parameters.items()
    }

    # Equipment-wide baseline: "how far from nominal is the machine overall".
    # Kept as a floor for cases where several parameters drift without
    # matching one clean fault signature — but on its own it understates a
    # fault that only touches one or two sensors, since the rest of the
    # (healthy) parameters drag the weighted average back up.
    overall_baseline = sum(severities[k] * p.weight for k, p in profile.parameters.items())

    best_name, best_score, second_score = None, 0.0, 0.0
    for name, ft in profile.failure_types.items():
        score = sum(severities.get(k, 0.0) * w for k, w in ft.heuristic_weights.items())
        if score > best_score:
            second_score = best_score
            best_score = score
            best_name = name
        elif score > second_score:
            second_score = score

    failure_type = None
    confidence = 0.55
    fault_severity = 0.0
    if best_name and best_score > 0.18:
        failure_type = best_name
        margin = best_score - second_score
        confidence = float(np.clip(0.55 + margin * 0.9, 0.4, 0.98))

        # Severity of the specific developing fault: weighted average using
        # only the parameters *that fault* affects, renormalized to those
        # parameters' own weights. This is what lets a Bearing Wear or Bag
        # Jam signature drive health all the way toward Critical instead of
        # plateauing because unrelated sensors are sitting calmly at nominal.
        ft = profile.failure_types[failure_type]
        weight_total = sum(ft.heuristic_weights.values())
        if weight_total > 0:
            fault_severity = (
                sum(severities.get(k, 0.0) * w for k, w in ft.heuristic_weights.items()) / weight_total
            )

    overall = max(overall_baseline, fault_severity)
    health_score = float(np.clip(100 * (1 - overall), 0, 100))
    risk_level = risk_level_for(health_score)
    failure_probability = float(np.clip(overall, 0, 1))

    recommendation, urgency = _recommendation_for(profile, failure_type, risk_level)
    est_ttf = _estimate_ttf(urgency, overall) if failure_type else None

    return {
        "health_score": round(health_score, 1),
        "risk_level": risk_level,
        "failure_probability": round(failure_probability, 3),
        "predicted_failure_type": failure_type,
        "confidence": round(confidence, 3),
        "estimated_time_to_failure": est_ttf,
        "recommendation": recommendation,
        "model_type": "heuristic",
    }

def predict(equipment_type: str, reading: dict) -> dict:
    """Single entry point used by the simulator (and available for real
    sensor input later): identify equipment -> pick model -> predict."""
    profile = get_profile(equipment_type)
    if profile.ml_backed and model_available(profile.key):
        return _predict_ml(profile, reading)
    return _predict_heuristic(profile, reading)
