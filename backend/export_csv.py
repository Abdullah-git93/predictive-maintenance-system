"""
Export every table in the CemGuard AI database to CSV files, ready to drop
into Excel, Google Sheets, or a report.

Usage (from the backend/ folder, with the venv activated):
    python export_csv.py
    python export_csv.py --out my_export_folder

Produces, inside the output folder (default: backend/export/):
    machines.csv
    sensor_readings.csv     (wide format: one column per sensor parameter
                              seen across all equipment types, blank where
                              not applicable to that reading's machine)
    predictions.csv
    alerts.csv
    maintenance_logs.csv

All tables include the machine's name and equipment type directly (not
just its ID) so the CSVs are readable on their own without needing to
cross-reference machines.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "cemguard.db"


def connect(db_path: Path) -> sqlite3.Connection:
    if not db_path.exists():
        raise SystemExit(
            f"Database not found at {db_path}\n"
            f"Run this from the backend/ folder, or pass --db to point at your .db file."
        )
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def machine_lookup(conn: sqlite3.Connection) -> dict[str, dict]:
    rows = conn.execute("SELECT id, name, equipment_type FROM machines").fetchall()
    return {r["id"]: {"name": r["name"], "equipment_type": r["equipment_type"]} for r in rows}


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print(f"  wrote {path.name}  ({len(rows)} rows)")


def export_machines(conn, machines, out_dir: Path) -> None:
    rows = conn.execute("SELECT id, name, equipment_type, status, created_at FROM machines").fetchall()
    data = [dict(r) for r in rows]
    write_csv(out_dir / "machines.csv", data, ["id", "name", "equipment_type", "status", "created_at"])


def export_sensor_readings(conn, machines, out_dir: Path) -> None:
    rows = conn.execute(
        "SELECT id, machine_id, timestamp, payload FROM sensor_readings ORDER BY timestamp"
    ).fetchall()

    parsed = []
    param_keys: set[str] = set()
    for r in rows:
        payload = json.loads(r["payload"])
        param_keys.update(payload.keys())
        parsed.append((r, payload))

    param_columns = sorted(param_keys)
    columns = ["id", "machine_id", "machine_name", "equipment_type", "timestamp", *param_columns]

    data = []
    for r, payload in parsed:
        m = machines.get(r["machine_id"], {"name": "?", "equipment_type": "?"})
        row = {
            "id": r["id"],
            "machine_id": r["machine_id"],
            "machine_name": m["name"],
            "equipment_type": m["equipment_type"],
            "timestamp": r["timestamp"],
        }
        for key in param_columns:
            row[key] = payload.get(key, "")
        data.append(row)

    write_csv(out_dir / "sensor_readings.csv", data, columns)


def export_predictions(conn, machines, out_dir: Path) -> None:
    rows = conn.execute(
        """SELECT id, machine_id, timestamp, health_score, risk_level, failure_probability,
                  predicted_failure_type, confidence, estimated_time_to_failure,
                  recommendation, model_type
           FROM predictions ORDER BY timestamp"""
    ).fetchall()

    columns = [
        "id", "machine_id", "machine_name", "equipment_type", "timestamp", "health_score",
        "risk_level", "failure_probability", "predicted_failure_type", "confidence",
        "estimated_time_to_failure", "recommendation", "model_type",
    ]
    data = []
    for r in rows:
        m = machines.get(r["machine_id"], {"name": "?", "equipment_type": "?"})
        row = dict(r)
        row["machine_name"] = m["name"]
        row["equipment_type"] = m["equipment_type"]
        data.append(row)

    write_csv(out_dir / "predictions.csv", data, columns)


def export_alerts(conn, machines, out_dir: Path) -> None:
    rows = conn.execute(
        """SELECT id, machine_id, severity, predicted_failure_type, message, recommendation,
                  created_at, resolved, resolved_at
           FROM alerts ORDER BY created_at"""
    ).fetchall()

    columns = [
        "id", "machine_id", "machine_name", "equipment_type", "severity",
        "predicted_failure_type", "message", "recommendation", "created_at",
        "resolved", "resolved_at",
    ]
    data = []
    for r in rows:
        m = machines.get(r["machine_id"], {"name": "?", "equipment_type": "?"})
        row = dict(r)
        row["machine_name"] = m["name"]
        row["equipment_type"] = m["equipment_type"]
        data.append(row)

    write_csv(out_dir / "alerts.csv", data, columns)


def export_maintenance_logs(conn, machines, out_dir: Path) -> None:
    rows = conn.execute(
        """SELECT id, machine_id, action, performed_by, created_at, related_alert_id
           FROM maintenance_logs ORDER BY created_at"""
    ).fetchall()

    columns = [
        "id", "machine_id", "machine_name", "equipment_type", "action",
        "performed_by", "created_at", "related_alert_id",
    ]
    data = []
    for r in rows:
        m = machines.get(r["machine_id"], {"name": "?", "equipment_type": "?"})
        row = dict(r)
        row["machine_name"] = m["name"]
        row["equipment_type"] = m["equipment_type"]
        data.append(row)

    write_csv(out_dir / "maintenance_logs.csv", data, columns)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export CemGuard AI data to CSV")
    parser.add_argument("--db", type=Path, default=DB_PATH, help="Path to the .db file")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "export", help="Output folder")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    conn = connect(args.db)
    machines = machine_lookup(conn)

    print(f"Exporting from {args.db} -> {args.out}/")
    export_machines(conn, machines, args.out)
    export_sensor_readings(conn, machines, args.out)
    export_predictions(conn, machines, args.out)
    export_alerts(conn, machines, args.out)
    export_maintenance_logs(conn, machines, args.out)
    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()