import hashlib
import json
from pathlib import Path

from ..schemas import Extraction
from .base import ProviderResult


class ReplayProvider:
    def __init__(self, fixture_path: Path):
        data = fixture_path.read_bytes()
        self.fingerprint = hashlib.sha256(data).hexdigest()
        self.entries = json.loads(data)

    def extract(self, text: str, *, record_id: str) -> ProviderResult:
        entry = self.entries.get(record_id)
        if entry is None or entry["source_sha256"] != hashlib.sha256(text.encode()).hexdigest():
            raise ValueError("no replay response matches this record and source")
        response = entry["response"]
        return ProviderResult(
            extraction=Extraction.model_validate(response),
            raw_response=json.dumps(response, sort_keys=True).encode(),
            model="replay",
        )
