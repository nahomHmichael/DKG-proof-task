import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path


def review_decision(
    directory: Path,
    record_id: str,
    field: str,
    expected_version: int,
    verdict: str,
    reviewer: str,
    reason: str,
) -> dict:
    reviewer, reason = reviewer.strip(), reason.strip()
    if verdict not in {"accepted", "rejected"} or not reviewer or not reason:
        raise ValueError("Provide an accepted or rejected verdict, reviewer, and reason")
    db_path = directory / "progress.sqlite"
    if not db_path.is_file() or not (directory / "manifest.json").is_file():
        raise ValueError("Review requires a completed run")
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT payload FROM records WHERE id = ?", (record_id,)).fetchone()
        proposals = json.loads(row[0])[1] if row else []
        proposal = next((item for item in proposals if item["field_name"] == field), None)
        if not proposal or proposal["review_status"] != "pending":
            raise ValueError("No pending proposal for this record and field")
        if proposal["version"] != expected_version:
            raise ValueError("Decision version conflict")
        db.execute(
            "CREATE TABLE IF NOT EXISTS reviews (record_id TEXT, field TEXT, event TEXT NOT NULL, "
            "PRIMARY KEY (record_id, field))"
        )
        prior = db.execute(
            "SELECT event FROM reviews WHERE record_id = ? AND field = ?", (record_id, field)
        ).fetchone()
        event = {
            "record_id": record_id,
            "field": field,
            "verdict": verdict,
            "reviewer": reviewer,
            "reason": reason,
            "version": expected_version + 1,
        }
        if prior:
            existing = json.loads(prior[0])
            if all(existing[key] == value for key, value in event.items()):
                return existing
            raise ValueError("Proposal already reviewed")
        event["reviewed_at"] = datetime.now(UTC).isoformat()
        db.execute("INSERT INTO reviews VALUES (?, ?, ?)", (record_id, field, json.dumps(event)))
        return event
