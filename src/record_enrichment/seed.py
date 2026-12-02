import csv
from pathlib import Path

from .schemas import SeedRecord


def load_seed(path: Path, selected_ids: tuple[str, ...] | None = None) -> list[SeedRecord]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"record_id", "organization_name", "domain", "source_url"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("missing required seed columns")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("duplicate seed columns")
        records = [SeedRecord.model_validate(row) for row in reader]
    ids = [r.record_id for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate record IDs")
    if selected_ids is not None:
        if set(selected_ids) - set(ids):
            raise ValueError("selected record IDs missing")
        by_id = {r.record_id: r for r in records}
        return [by_id[i] for i in selected_ids]
    return records
