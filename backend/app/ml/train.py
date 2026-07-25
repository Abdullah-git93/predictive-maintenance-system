"""
Trains the two fully-implemented equipment models: Crusher and Rotary Kiln.

Per the brief: this is a software prototype using simulated sensor data
instead of real plant sensors, so training data here is synthetically
generated from the same nominal/warn/critical thresholds the simulator
uses (see simulation/profiles.py) — meaning the live simulator and the
trained models agree on what "normal" and "failing" look like.

For each equipment type this fits two real scikit-learn models:
  - RandomForestRegressor  -> predicts health_score (0-100)
  - RandomForestClassifier -> predicts failure_type ("Normal" or one of
                               the equipment's failure modes), with
                               predict_proba giving the confidence score

Run directly:  python -m app.ml.train
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, r2_score
from sklearn.model_selection import train_test_split

from app.simulation.profiles import EQUIPMENT_PROFILES, EquipmentProfile

MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models_store"
RNG = np.random.default_rng(42)
N_ROWS = 6000
NORMAL_SHARE = 0.35


def generate_dataset(profile: EquipmentProfile, n_rows: int = N_ROWS):
    param_keys = profile.parameter_keys
    failure_names = profile.failure_names

    X = np.zeros((n_rows, len(param_keys)))
    y_health = np.zeros(n_rows)
    y_failure = np.empty(n_rows, dtype=object)

    for i in range(n_rows):
        if RNG.random() < NORMAL_SHARE:
            dominant = "Normal"
            severity = float(RNG.uniform(0, 0.15))
        else:
            dominant = str(RNG.choice(failure_names))
            severity = float(RNG.uniform(0.05, 1.25))

        ft = profile.failure_types.get(dominant)
        for j, key in enumerate(param_keys):
            param = profile.parameters[key]
            value = param.nominal + RNG.normal(0, param.noise * 1.5)
            if ft is not None:
                weight = ft.heuristic_weights.get(key)
                ramp = ft.ramp_bias.get(key)
                if weight and ramp:
                    span = abs(param.crit - param.nominal)
                    value += ramp * span * severity * weight
            X[i, j] = value

        health = float(np.clip(100 * (1 - severity) + RNG.normal(0, 2), 0, 100))
        y_health[i] = health
        y_failure[i] = dominant

    return X, y_health, y_failure, param_keys


def train_equipment(equipment_key: str) -> None:
    profile = EQUIPMENT_PROFILES[equipment_key]
    X, y_health, y_failure, param_keys = generate_dataset(profile)

    X_train, X_test, yh_train, yh_test, yf_train, yf_test = train_test_split(
        X, y_health, y_failure, test_size=0.2, random_state=42
    )

    # NB: with only 4-5 features, a handful of shallow trees matches
    # hundreds of deep ones on both R^2 and accuracy but at ~1/20th the
    # file size (tested: 250 trees/depth 10-12 -> ~27MB/model vs.
    # 80 trees/depth 8 -> ~1.4MB/model, same accuracy to 3 decimal places).
    regressor = RandomForestRegressor(n_estimators=80, max_depth=8, random_state=42, n_jobs=-1)
    regressor.fit(X_train, yh_train)
    r2 = r2_score(yh_test, regressor.predict(X_test))

    classifier = RandomForestClassifier(n_estimators=80, max_depth=8, random_state=42, n_jobs=-1)
    classifier.fit(X_train, yf_train)
    acc = accuracy_score(yf_test, classifier.predict(X_test))

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"regressor": regressor, "classifier": classifier, "feature_order": param_keys},
        MODELS_DIR / f"{equipment_key}.joblib",
        compress=3,
    )
    print(
        f"[{equipment_key}] trained on {len(X)} synthetic rows — "
        f"health R^2={r2:.3f}, failure-type accuracy={acc:.3f}"
    )


def train_all() -> None:
    for key, profile in EQUIPMENT_PROFILES.items():
        if profile.ml_backed:
            train_equipment(key)


if __name__ == "__main__":
    train_all()
