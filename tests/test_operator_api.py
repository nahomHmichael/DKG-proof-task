from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from record_enrichment.api import create_app
from record_enrichment.cli import app


def test_operator_approval_changes_export(tmp_path):
    sample = Path("data/sample")
    result = CliRunner().invoke(
        app,
        [
            "run",
            "--input",
            str(sample / "seed.csv"),
            "--replay",
            str(sample / "replay.json"),
            "--output",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    run = next(tmp_path.iterdir())
    client = TestClient(create_app(tmp_path, "test-token"))
    url = f"/runs/{run.name}/final-values"
    headers = {"Authorization": "Bearer test-token"}
    assert client.get(url).status_code == 401
    assert client.get(url, headers=headers).json()[0]["founded_year"] == "2001"
    response = client.post(
        f"/runs/{run.name}/records/a/reviews/founded_year",
        headers=headers,
        json={
            "expected_version": 1,
            "verdict": "accepted",
            "reviewer": "Operator",
            "reason": "Verified against source",
        },
    )
    assert response.status_code == 200, response.text
    assert client.get(url, headers=headers).json()[0]["founded_year"] == "2000"
