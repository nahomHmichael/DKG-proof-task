import json
import os
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .exports import final_values
from .review import review_decision


class ReviewRequest(BaseModel):
    expected_version: int = Field(ge=1)
    verdict: str
    reviewer: str = Field(min_length=1, max_length=128)
    reason: str = Field(min_length=1, max_length=2000)


def create_app(root: Path, token: str) -> FastAPI:
    if not token.strip():
        raise ValueError("An operator token is required")
    bearer = HTTPBearer(auto_error=False)

    def authorize(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if not credentials or not secrets.compare_digest(
            credentials.credentials.encode(), token.encode()
        ):
            raise HTTPException(
                401, "Invalid operator token", headers={"WWW-Authenticate": "Bearer"}
            )

    app = FastAPI(
        dependencies=[Depends(authorize)], docs_url=None, redoc_url=None, openapi_url=None
    )

    def completed(run_id: UUID) -> Path:
        directory = root / str(run_id)
        if not (directory / "manifest.json").is_file():
            raise HTTPException(404, "Completed run not found")
        return directory

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/runs/{run_id}/final-values")
    def export(run_id: UUID):
        return final_values(completed(run_id))

    @app.get("/runs/{run_id}/records/{record_id}/reviews/{field}")
    def current_review(run_id: UUID, record_id: str, field: str):
        path = completed(run_id) / "progress.sqlite"
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='reviews'"
            ).fetchone():
                return {}
            row = db.execute(
                "SELECT event FROM reviews WHERE record_id=? AND field=?", (record_id, field)
            ).fetchone()
            return json.loads(row[0]) if row else {}

    @app.post("/runs/{run_id}/records/{record_id}/reviews/{field}")
    def review(run_id: UUID, record_id: str, field: str, body: ReviewRequest):
        try:
            return review_decision(completed(run_id), record_id, field, **body.model_dump())
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from None

    return app


def from_environment() -> FastAPI:
    return create_app(
        Path(os.getenv("ENRICH_RUNS", ".enrichment")), os.environ["ENRICH_OPERATOR_TOKEN"]
    )
