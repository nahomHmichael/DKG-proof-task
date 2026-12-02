from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator

FIELDS = ("founded_year", "hq_country", "description")
OUTPUT_COLUMNS = (
    "record_id",
    "organization_name",
    "domain",
    "field_name",
    "old_value",
    "new_value",
    "write_action",
    "decision_reason",
    "source_url",
    "retrieved_at",
    "run_id",
    "fetch_transform",
    "extraction_transform",
    "validation_transform",
    "transform_chain",
    "evidence",
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SeedRecord(StrictModel):
    record_id: str = Field(min_length=1, max_length=200)
    organization_name: str = Field(min_length=1, max_length=500)
    domain: str = Field(min_length=1, max_length=253)
    source_url: str = Field(max_length=4096)
    founded_year: str = ""
    hq_country: str = ""
    description: str = ""

    @field_validator("record_id", "organization_name", "domain", "source_url")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("required value is blank")
        return value.strip()

    @field_validator("domain")
    @classmethod
    def domain_only(cls, value):
        if any(c in value for c in "/:@?#\\ ") or "." not in value:
            raise ValueError("domain must be a hostname")
        return value.lower().rstrip(".")

    @field_validator("source_url")
    @classmethod
    def web_url(cls, value):
        url = urlsplit(value)
        if url.scheme not in ("http", "https") or not url.hostname or url.username or url.password:
            raise ValueError("source must be an HTTP(S) URL without credentials")
        return value


class Extraction(StrictModel):
    founded_year: str | None
    founded_year_evidence: str | None
    hq_country: str | None
    hq_country_evidence: str | None
    description: str | None
    description_evidence: str | None


class Decision(StrictModel):
    record_id: str
    organization_name: str
    domain: str
    field_name: str
    old_value: str
    new_value: str
    write_action: Literal["INSERTED", "UPDATED", "LEFT_ALONE"]
    decision_reason: str
    source_url: str
    retrieved_at: str = ""
    run_id: str = ""
    fetch_transform: str = "http_fetch_v2"
    extraction_transform: str = "structured_extract_v2"
    validation_transform: str = "field_validation_v2"
    transform_chain: str = "fetch -> clean -> extract -> validate -> decide"
    evidence: str
    policy_version: str = "v2"
    review_status: Literal["pending", "accepted", "rejected", "not_required"] = "not_required"
    version: int = 1
    evidence_span: tuple[int, int] | None = None
