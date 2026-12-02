from pathlib import Path

from typer.testing import CliRunner


def test_resume_refuses_changed_fixture(tmp_path):
    from record_enrichment.cli import app

    sample = Path("data/sample")
    fixture = tmp_path / "replay.json"
    fixture.write_bytes((sample / "replay.json").read_bytes())
    output = tmp_path / "runs"
    args = ["--input", str(sample / "seed.csv"), "--replay", str(fixture), "--output", str(output)]
    runner = CliRunner()
    assert runner.invoke(app, ["run", *args]).exit_code == 0
    directory = next(output.iterdir())
    assert runner.invoke(app, ["run", *args, "--resume", directory.name]).exit_code == 0
    fixture.write_bytes(fixture.read_bytes() + b" ")
    assert runner.invoke(app, ["run", *args, "--resume", directory.name]).exit_code == 1
    assert len(list(output.iterdir())) == 1


def test_resume_skips_checkpointed_record_after_interruption(tmp_path, monkeypatch):
    import json

    from record_enrichment.cli import app
    from record_enrichment.providers.replay import ReplayProvider

    sample = Path("data/sample")
    args = [
        "run",
        "--input",
        str(sample / "seed.csv"),
        "--replay",
        str(sample / "replay.json"),
        "--output",
        str(tmp_path),
    ]
    actual_extract = ReplayProvider.extract
    calls = []

    def extract(provider, text, *, record_id):
        calls.append(record_id)
        if calls == ["a", "b"]:
            raise RuntimeError("simulated interruption")
        return actual_extract(provider, text, record_id=record_id)

    monkeypatch.setattr(ReplayProvider, "extract", extract)
    runner = CliRunner()
    interrupted = runner.invoke(app, args)
    assert isinstance(interrupted.exception, RuntimeError)
    directory = next(tmp_path.iterdir())
    assert not (directory / "manifest.json").exists()
    resumed = runner.invoke(app, [*args, "--resume", directory.name])
    assert resumed.exit_code == 0, resumed.output
    assert calls == ["a", "b", "b"]
    decisions = json.loads((directory / "decisions.json").read_bytes())
    assert len({(row["record_id"], row["field_name"]) for row in decisions}) == len(decisions) == 6
    assert {row["run_id"] for row in decisions} == {directory.name}
    assert runner.invoke(app, ["verify", str(directory)]).exit_code == 0
