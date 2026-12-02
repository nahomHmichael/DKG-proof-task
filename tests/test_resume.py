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
