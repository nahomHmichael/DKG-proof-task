"""Score verified proposals before any operator overrides."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from .artifacts import ArtifactStore


def evaluate(directory: Path, labels: Path) -> dict:
    manifest = json.loads((directory / "manifest.json").read_bytes())
    hashes = manifest["artifacts"]
    store = ArtifactStore(directory / "artifacts")
    payload = store.read(hashes["decisions"])
    if store.verify(hashes) or payload != (directory / "decisions.json").read_bytes():
        raise ValueError("Run verification failed")
    expected = {}
    rows = json.loads(labels.read_bytes())
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty label array")
    for row in rows:
        if not isinstance(row, list) or len(row) != 5 or not all(isinstance(x, str) for x in row):
            raise ValueError("Each label must contain five strings")
        key = tuple(row[:2])
        if key in expected:
            raise ValueError("Duplicate label")
        expected[key] = row[2:]
    fields = defaultdict(Counter)
    correct = valid = proposed = 0
    for item in json.loads(payload):
        record, field = item["record_id"], item["field_name"]
        if (record, field) not in expected:
            raise ValueError("Unlabeled or duplicate decision")
        value, action, status = expected.pop((record, field))
        candidate = item["new_value"] if item["write_action"] != "LEFT_ALONE" else ""
        counts = fields[field]
        counts["expected"] += bool(value)
        counts["proposed"] += bool(candidate)
        counts["matched"] += bool(candidate) and candidate == value
        correct += (candidate, item["write_action"], item["review_status"]) == (
            value,
            action,
            status,
        )
        if candidate:
            proposed += 1
            source = store.read(hashes[f"{record}/clean"]).decode()
            span = item.get("evidence_span")
            if span:
                start, end = span
                valid += 0 <= start < end <= len(source) and source[start:end] == item["evidence"]
    if expected:
        raise ValueError("Missing decisions for supplied labels")
    for counts in fields.values():
        for metric, denominator in (("precision", "proposed"), ("recall", "expected")):
            counts[metric] = (
                counts["matched"] / counts[denominator] if counts[denominator] else None
            )
    return {
        "policy": manifest["policy"],
        "total": len(rows),
        "correct": correct,
        "accuracy": correct / len(rows),
        "valid_spans": valid,
        "proposals": proposed,
        "fields": dict(fields),
        "passed": correct == len(rows) and valid == proposed,
    }
