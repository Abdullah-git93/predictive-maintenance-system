"""
Equipment knowledge base — the single source of truth for what "normal"
looks like on each of the six machine types, what can go wrong, and what an
engineer should do about it.

This is read by three consumers:
  1. simulation/engine.py   -> generates realistic live sensor values and
                               ramps them toward a failure signature when a
                               fault is injected.
  2. ml/prediction_engine.py -> the heuristic scorer (Raw Mill, Coal Mill,
                               Cement Mill, Packing Machine) uses the
                               thresholds + failure weights directly.
  3. ml/train.py             -> the Crusher and Rotary Kiln synthetic
                               training-data generator reuses the same
                               nominal/warn/crit numbers so the simulator
                               and the trained models agree on what
                               "normal" means.

Only Crusher and Rotary Kiln ship trained scikit-learn models in this
prototype (per the brief's own suggestion: implement 1-2 fully, simulate
the rest with the same output contract). Everything below is written so
the remaining four are a drop-in replacement away from real models —
just point `ml_backed` at True and add a trained model file.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Direction = Literal["high_bad", "low_bad", "deviation_bad"]

HEALTH_BANDS: list[tuple[int, int, str]] = [
    (90, 100, "excellent"),
    (75, 89, "healthy"),
    (50, 74, "monitor"),
    (25, 49, "warning"),
    (0, 24, "critical"),
]


def risk_level_for(score: float) -> str:
    score = max(0, min(100, round(score)))
    for lo, hi, label in HEALTH_BANDS:
        if lo <= score <= hi:
            return label
    return "critical"


@dataclass
class Parameter:
    key: str
    label: str
    unit: str
    nominal: float
    warn: float
    crit: float
    direction: Direction
    weight: float          # contribution to overall health score (per-equipment weights sum to 1)
    noise: float           # stddev of per-tick random-walk noise, in the parameter's own units


@dataclass
class FailureType:
    name: str
    heuristic_weights: dict[str, float]   # param_key -> contribution (heuristic classifier)
    ramp_bias: dict[str, int]             # param_key -> +1 (push up) / -1 (push down) when injected
    recommendation: list[str]
    urgency: Literal["hours", "day", "week"]


@dataclass
class EquipmentProfile:
    key: str
    label: str
    ml_backed: bool
    parameters: dict[str, Parameter] = field(default_factory=dict)
    failure_types: dict[str, FailureType] = field(default_factory=dict)

    @property
    def parameter_keys(self) -> list[str]:
        return list(self.parameters.keys())

    @property
    def failure_names(self) -> list[str]:
        return list(self.failure_types.keys())


def _p(key, label, unit, nominal, warn, crit, direction, weight, noise) -> Parameter:
    return Parameter(key, label, unit, nominal, warn, crit, direction, weight, noise)


def _f(name, heuristic_weights, ramp_bias, recommendation, urgency) -> FailureType:
    return FailureType(name, heuristic_weights, ramp_bias, recommendation, urgency)


EQUIPMENT_PROFILES: dict[str, EquipmentProfile] = {
    "crusher": EquipmentProfile(
        key="crusher",
        label="Crusher",
        ml_backed=True,
        parameters={
            "bearing_temperature": _p("bearing_temperature", "Bearing Temperature", "°C", 65, 80, 95, "high_bad", 0.35, 0.6),
            "motor_current": _p("motor_current", "Motor Current", "A", 45, 58, 70, "high_bad", 0.30, 0.5),
            "vibration": _p("vibration", "Vibration", "mm/s", 3.0, 5.5, 8.0, "high_bad", 0.25, 0.15),
            "shaft_rpm": _p("shaft_rpm", "Shaft RPM", "rpm", 1000, 1030, 1060, "deviation_bad", 0.10, 3),
        },
        failure_types={
            "Bearing Wear": _f(
                "Bearing Wear",
                {"bearing_temperature": 0.6, "vibration": 0.4},
                {"bearing_temperature": 1, "vibration": 1},
                [
                    "Inspect the bearing housing for heat discoloration and lubricant breakdown.",
                    "Grease or replace the affected bearing.",
                    "Reduce throughput until the bearing is serviced.",
                ],
                "day",
            ),
            "Motor Overload": _f(
                "Motor Overload",
                {"motor_current": 0.85, "vibration": 0.15},
                {"motor_current": 1},
                [
                    "Check for feed blockage or oversized material causing excess load.",
                    "Verify motor cooling and ventilation.",
                    "Trip and inspect the motor if current stays above the critical limit.",
                ],
                "hours",
            ),
            "Shaft Misalignment": _f(
                "Shaft Misalignment",
                {"vibration": 0.5, "shaft_rpm": 0.5},
                {"vibration": 1, "shaft_rpm": 1},
                [
                    "Perform a laser alignment check on the drive shaft.",
                    "Inspect couplings for wear or looseness.",
                    "Schedule shaft realignment during the next maintenance window.",
                ],
                "day",
            ),
            "Excessive Vibration": _f(
                "Excessive Vibration",
                {"vibration": 0.9, "bearing_temperature": 0.1},
                {"vibration": 1},
                [
                    "Inspect for loose mounting bolts or foundation cracks.",
                    "Check for material buildup causing imbalance.",
                    "Stop the crusher if vibration exceeds the critical limit.",
                ],
                "hours",
            ),
        },
    ),
    "rotary_kiln": EquipmentProfile(
        key="rotary_kiln",
        label="Rotary Kiln",
        ml_backed=True,
        parameters={
            "shell_temperature": _p("shell_temperature", "Shell Temperature", "°C", 310, 350, 400, "high_bad", 0.30, 2.5),
            "burner_temperature": _p("burner_temperature", "Burner Temperature", "°C", 900, 960, 1030, "high_bad", 0.25, 4),
            "kiln_speed": _p("kiln_speed", "Kiln Speed", "rpm", 3.3, 3.6, 3.9, "deviation_bad", 0.15, 0.05),
            "fuel_flow": _p("fuel_flow", "Fuel Flow", "kg/h", 2200, 1900, 1600, "low_bad", 0.15, 30),
            "draft_pressure": _p("draft_pressure", "Draft Pressure", "Pa", -30, -50, -70, "deviation_bad", 0.15, 2),
        },
        failure_types={
            "Refractory Damage": _f(
                "Refractory Damage",
                {"shell_temperature": 0.7, "burner_temperature": 0.3},
                {"shell_temperature": 1},
                [
                    "Conduct a shell scan to locate the hot spot.",
                    "Inspect the refractory lining at the affected zone.",
                    "Plan a refractory relining during the next kiln stop.",
                ],
                "day",
            ),
            "Overheating": _f(
                "Overheating",
                {"shell_temperature": 0.4, "burner_temperature": 0.6},
                {"shell_temperature": 1, "burner_temperature": 1},
                [
                    "Reduce the fuel firing rate to bring temperatures down.",
                    "Check kiln draft and cooling air settings.",
                    "Inspect for refractory failure if temperatures don't stabilize.",
                ],
                "hours",
            ),
            "Burner Failure": _f(
                "Burner Failure",
                {"draft_pressure": 0.4, "fuel_flow": 0.3, "burner_temperature": 0.3},
                {"burner_temperature": -1, "draft_pressure": -1},
                [
                    "Inspect burner assembly and igniter for flame instability.",
                    "Check the fuel nozzle for blockage or wear.",
                    "Replace the nozzle within 12 hours if the flame remains unstable.",
                ],
                "hours",
            ),
            "Fuel Supply Problems": _f(
                "Fuel Supply Problems",
                {"fuel_flow": 0.7, "draft_pressure": 0.3},
                {"fuel_flow": -1},
                [
                    "Check fuel line pressure and pump performance.",
                    "Inspect fuel filters for blockage.",
                    "Verify fuel tank levels and supply valve operation.",
                ],
                "day",
            ),
        },
    ),
    "raw_mill": EquipmentProfile(
        key="raw_mill",
        label="Raw Mill",
        ml_backed=False,
        parameters={
            "motor_current": _p("motor_current", "Motor Current", "A", 160, 190, 220, "high_bad", 0.30, 4),
            "differential_pressure": _p("differential_pressure", "Differential Pressure", "mbar", 55, 70, 85, "high_bad", 0.25, 2),
            "feed_rate": _p("feed_rate", "Feed Rate", "t/h", 180, 150, 120, "low_bad", 0.15, 5),
            "vibration": _p("vibration", "Vibration", "mm/s", 3.5, 6.0, 8.5, "high_bad", 0.20, 0.2),
            "outlet_temperature": _p("outlet_temperature", "Outlet Temperature", "°C", 95, 110, 125, "high_bad", 0.10, 1.5),
        },
        failure_types={
            "Grinding Roller Wear": _f(
                "Grinding Roller Wear",
                {"vibration": 0.6, "motor_current": 0.4},
                {"vibration": 1, "motor_current": 1},
                [
                    "Inspect grinding rollers and table liners for wear.",
                    "Check the roller pressure hydraulic system.",
                    "Schedule roller resurfacing or replacement.",
                ],
                "day",
            ),
            "Blockage": _f(
                "Blockage",
                {"differential_pressure": 0.6, "feed_rate": 0.4},
                {"differential_pressure": 1, "feed_rate": -1},
                [
                    "Check the mill inlet and reject gate for material buildup.",
                    "Reduce feed rate until pressure normalizes.",
                    "Inspect the classifier for blockage.",
                ],
                "hours",
            ),
            "Motor Overload": _f(
                "Motor Overload",
                {"motor_current": 0.8, "outlet_temperature": 0.2},
                {"motor_current": 1, "outlet_temperature": 1},
                [
                    "Check for excess bed depth or oversized feed material.",
                    "Inspect the motor cooling system.",
                    "Reduce load until motor current returns to normal.",
                ],
                "hours",
            ),
        },
    ),
    "coal_mill": EquipmentProfile(
        key="coal_mill",
        label="Coal Mill",
        ml_backed=False,
        parameters={
            "mill_temperature": _p("mill_temperature", "Mill Temperature", "°C", 70, 85, 100, "high_bad", 0.30, 1.5),
            "pressure": _p("pressure", "Pressure", "mbar", 40, 55, 70, "high_bad", 0.20, 2),
            "vibration": _p("vibration", "Vibration", "mm/s", 3.2, 5.5, 8.0, "high_bad", 0.20, 0.2),
            "motor_current": _p("motor_current", "Motor Current", "A", 120, 145, 170, "high_bad", 0.15, 3),
            "air_flow": _p("air_flow", "Air Flow", "m³/h", 8500, 7200, 6000, "low_bad", 0.15, 150),
        },
        failure_types={
            "Fire Risk": _f(
                "Fire Risk",
                {"mill_temperature": 0.7, "air_flow": 0.3},
                {"mill_temperature": 1, "air_flow": -1},
                [
                    "Trigger the inertisation procedure if temperature keeps rising.",
                    "Check the coal feed for smouldering material.",
                    "Inspect and increase inert gas / cooling air flow immediately.",
                ],
                "hours",
            ),
            "Blockage": _f(
                "Blockage",
                {"pressure": 0.6, "air_flow": 0.4},
                {"pressure": 1, "air_flow": -1},
                [
                    "Inspect the mill classifier and reject chute for buildup.",
                    "Check the coal feeder for oversized lumps.",
                    "Clear the blockage and verify airflow recovers.",
                ],
                "day",
            ),
            "Excessive Wear": _f(
                "Excessive Wear",
                {"vibration": 0.6, "motor_current": 0.4},
                {"vibration": 1, "motor_current": 1},
                [
                    "Inspect grinding elements for wear.",
                    "Check table and roller clearances.",
                    "Plan grinding element replacement at the next stop.",
                ],
                "day",
            ),
        },
    ),
    "cement_mill": EquipmentProfile(
        key="cement_mill",
        label="Cement Mill",
        ml_backed=False,
        parameters={
            "motor_current": _p("motor_current", "Motor Current", "A", 210, 245, 280, "high_bad", 0.30, 4),
            "vibration": _p("vibration", "Vibration", "mm/s", 3.4, 6.0, 8.5, "high_bad", 0.25, 0.2),
            "feed_rate": _p("feed_rate", "Feed Rate", "t/h", 140, 115, 95, "low_bad", 0.15, 4),
            "outlet_temperature": _p("outlet_temperature", "Outlet Temperature", "°C", 105, 120, 135, "high_bad", 0.10, 1.5),
            "separator_speed": _p("separator_speed", "Separator Speed", "rpm", 75, 90, 105, "deviation_bad", 0.20, 2),
        },
        failure_types={
            "Grinding Media Wear": _f(
                "Grinding Media Wear",
                {"vibration": 0.6, "motor_current": 0.4},
                {"vibration": 1, "motor_current": 1},
                [
                    "Inspect the grinding media charge and liner wear.",
                    "Perform a mill audit to check ball/media distribution.",
                    "Plan media top-up or liner replacement.",
                ],
                "week",
            ),
            "Separator Failure": _f(
                "Separator Failure",
                {"separator_speed": 0.8, "outlet_temperature": 0.2},
                {"separator_speed": 1, "outlet_temperature": 1},
                [
                    "Check the separator drive and rotor speed sensor.",
                    "Inspect separator vanes and bearings.",
                    "Verify product fineness against target.",
                ],
                "day",
            ),
            "Motor Problems": _f(
                "Motor Problems",
                {"motor_current": 0.85, "feed_rate": 0.15},
                {"motor_current": 1, "feed_rate": -1},
                [
                    "Check motor winding temperature and load trend.",
                    "Inspect the drive coupling and gearbox.",
                    "Reduce feed rate until motor current stabilizes.",
                ],
                "hours",
            ),
        },
    ),
    "packing_machine": EquipmentProfile(
        key="packing_machine",
        label="Packing Machine",
        ml_backed=False,
        parameters={
            "conveyor_speed": _p("conveyor_speed", "Conveyor Speed", "m/min", 45, 30, 15, "low_bad", 0.25, 1.5),
            "motor_current": _p("motor_current", "Motor Current", "A", 18, 24, 30, "high_bad", 0.20, 0.6),
            "air_pressure": _p("air_pressure", "Air Pressure", "bar", 6.0, 4.8, 3.6, "low_bad", 0.25, 0.15),
            "bag_count": _p("bag_count", "Bag Count", "bags/min", 40, 25, 10, "low_bad", 0.10, 2),
            "conveyor_motor_temperature": _p("conveyor_motor_temperature", "Conveyor Motor Temperature", "°C", 55, 70, 85, "high_bad", 0.20, 1.2),
        },
        failure_types={
            "Conveyor Failure": _f(
                "Conveyor Failure",
                {"conveyor_speed": 0.6, "conveyor_motor_temperature": 0.4},
                {"conveyor_speed": -1, "conveyor_motor_temperature": 1},
                [
                    "Inspect conveyor belt tension and rollers.",
                    "Check for belt slippage or motor overheating.",
                    "Stop the line and clear any obstruction on the conveyor.",
                ],
                "hours",
            ),
            "Pneumatic Failure": _f(
                "Pneumatic Failure",
                {"air_pressure": 0.9, "conveyor_speed": 0.1},
                {"air_pressure": -1},
                [
                    "Check compressor output and air lines for leaks.",
                    "Inspect the filter/regulator/lubricator unit.",
                    "Verify pneumatic valve actuation on the packer spout.",
                ],
                "hours",
            ),
            "Motor Failure": _f(
                "Motor Failure",
                {"motor_current": 0.6, "conveyor_motor_temperature": 0.4},
                {"motor_current": 1, "conveyor_motor_temperature": 1},
                [
                    "Check motor current draw against rated load.",
                    "Inspect motor bearings and windings for overheating.",
                    "Replace the motor if the thermal cutoff keeps tripping.",
                ],
                "hours",
            ),
            "Bag Jam": _f(
                "Bag Jam",
                {"conveyor_speed": 0.5, "bag_count": 0.5},
                {"conveyor_speed": -1, "bag_count": -1},
                [
                    "Clear jammed bags from the spout and conveyor.",
                    "Check the bag placement/alignment sensor.",
                    "Inspect the spout clamp and cutoff mechanism.",
                ],
                "hours",
            ),
        },
    ),
}


def get_profile(equipment_type: str) -> EquipmentProfile:
    try:
        return EQUIPMENT_PROFILES[equipment_type]
    except KeyError as exc:
        raise ValueError(f"Unknown equipment type: {equipment_type}") from exc


DEFAULT_MACHINES: list[tuple[str, str]] = [
    ("Crusher-01", "crusher"),
    ("Raw Mill-01", "raw_mill"),
    ("Coal Mill-01", "coal_mill"),
    ("Rotary Kiln-01", "rotary_kiln"),
    ("Cement Mill-01", "cement_mill"),
    ("Packing Machine-01", "packing_machine"),
]
