import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .artifacts import ArtifactStore


def final_values(directory: Path) -> list[dict]:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    store = ArtifactStore(directory / "artifacts")
    decisions = json.loads(store.read(manifest["artifacts"]["decisions"]))
    with closing(
        sqlite3.connect((directory / "progress.sqlite").resolve().as_uri() + "?mode=ro", uri=True)
    ) as db:
        exists = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='reviews'"
        ).fetchone()
        reviews = (
            {
                (record, field): json.loads(event)
                for record, field, event in db.execute(
                    "SELECT record_id, field, event FROM reviews"
                )
            }
            if exists
            else {}
        )
    records = {}
    for row in decisions:
        key = row["record_id"], row["field_name"]
        event = reviews.get(key)
        applied = row["review_status"] == "accepted" or (
            row["review_status"] == "pending"
            and event is not None
            and event["version"] == row["version"] + 1
            and event["verdict"] == "accepted"
        )
        record = records.setdefault(
            key[0],
            {
                "record_id": key[0],
                "organization_name": row["organization_name"],
                "domain": row["domain"],
            },
        )
        record[key[1]] = row["new_value"] if applied else row["old_value"]
    return list(records.values())
