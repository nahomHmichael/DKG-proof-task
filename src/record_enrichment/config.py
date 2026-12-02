from typing import Literal

from pydantic import Field

from .schemas import StrictModel


class RunConfig(StrictModel):
    provider: Literal["replay", "gemini"] = "replay"
    model: str = ""
    policy: Literal["v1", "v2"] = "v2"
    concurrency: int = Field(default=4, ge=1, le=32)
    max_records: int = Field(default=20000, ge=1, le=100000)
    max_requests: int = Field(default=60000, ge=1)
    max_tokens: int = Field(default=1000000000, ge=1)
    max_source_chars: int = Field(default=32000, ge=1, le=32000)
    max_output_tokens: int = Field(default=1024, ge=1, le=4096)
    max_attempts: int = Field(default=3, ge=1, le=5)
    domain_interval: float = Field(default=1.0, ge=0.0)
    price_version: str = "unknown"
    input_price_per_million: float | None = Field(default=None, ge=0)
    output_price_per_million: float | None = Field(default=None, ge=0)
