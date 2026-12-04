import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from validate_snapshot import validate_snapshot

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = PROJECT_ROOT / "data" / "device_health.db"

def get_connection(db_path = DATABASE_PATH):
    connection = sqlite3.connect(db_path)
    connection.execute("Pragma foreign_keys = ON;")
    return connection

class SnapshotRejected(Exception):
    pass

def ingest_snapshot(snapshot, db_path = DATABASE_PATH):
    errors = validate_snapshot(snapshot)
    if errors:
        raise SnapshotRejected("; ".join(errors))

    received_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")    

    connection = get_connection(db_path)
    try:
        with connection:
            connection.execute(
                "INSERT OR IGNORE INTO devices (device_id) VALUES (?)",
                (snapshot["device_id"],),
            )
            connection.execute(
            """
            INSERT INTO collection_runs (
            run_id, device_id, schema_version, collector_version, 
            collection_started_at_utc, collection_finished_at_utc, 
            received_at_utc, errors_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
             """, 
            (
                snapshot["run_id"],
                snapshot["device_id"],
                snapshot["schema_version"],
                snapshot["collector_version"],
                snapshot["collection_started_at_utc"],
                snapshot["collection_finished_at_utc"],
                received_at,
                json.dumps(snapshot["errors"])
            ),
        
            )
            metrics = snapshot["metrics"]
            if metrics:
                connection.execute(
                    """
                    INSERT INTO disk_samples (run_id, disk_free_bytes, disk_total_bytes)
                    VALUES (?, ?, ?)
                    """,
                    (
                        snapshot["run_id"],
                        metrics["disk_free_bytes"],
                        metrics["disk_total_bytes"],
                    ),
                )
            return "inserted"
    except sqlite3.IntegrityError:
        if "collection_runs.run_id" in str(e):
            return "duplicate"
        raise
    finally:
        connection.close()

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Ingest a snapshot JSON file.")
    parser.add_argument("snapshot_path", type=Path)
    args = parser.parse_args()

    with args.snapshot_path.open("r", encoding = "utf-8-sig") as f:
        snapshot = json.load(f)

    try:
        print(ingest_snapshot(snapshot))
    except SnapshotRejected as e:
        print(f"Rejected: {e}")

if __name__ == "__main__":
    main()