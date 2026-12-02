from dataclasses import dataclass
from typing import Protocol

from ..schemas import Extraction


@dataclass(frozen=True)
class ProviderResult:
    extraction: Extraction
    raw_response: bytes
    model: str
    prompt_hash: str | None = None
    schema_hash: str | None = None
    usage: dict[str, int] | None = None


class Provider(Protocol):
    def extract(self, text: str, *, record_id: str) -> ProviderResult: ...
