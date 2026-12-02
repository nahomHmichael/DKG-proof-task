import json
from pathlib import Path

from typer.testing import CliRunner


def test_offline_demo(tmp_path, monkeypatch):
    from record_enrichment.cli import app

    def forbidden(*args, **kwargs):
        raise AssertionError("offline demo attempted networking")

    monkeypatch.setattr("socket.getaddrinfo", forbidden)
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
    decisions = json.loads((run / "decisions.json").read_bytes())
    assert len(decisions) == 6
    assert decisions[0]["review_status"] == "pending"
    assert decisions[4]["write_action"] == "LEFT_ALONE"
    assert CliRunner().invoke(app, ["verify", str(run)]).exit_code == 0
    digest = json.loads((run / "manifest.json").read_bytes())["artifacts"]["a/raw"]
    (run / "artifacts" / digest).write_bytes(b"tampered")
    assert CliRunner().invoke(app, ["verify", str(run)]).exit_code == 1
