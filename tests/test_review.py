from pathlib import Path

from typer.testing import CliRunner

from record_enrichment.cli import app


def test_review_is_audited_and_cannot_be_reversed(tmp_path):
    runner = CliRunner()
    sample = Path("data/sample")
    result = runner.invoke(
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
    directory = next(tmp_path.iterdir())
    original = (directory / "decisions.json").read_bytes()
    args = [
        "review",
        str(directory),
        "a",
        "founded_year",
        "--reviewer",
        "Operator",
        "--reason",
        "Verified source",
        "--expected-version",
        "1",
    ]
    accepted = runner.invoke(app, [*args, "--verdict", "accepted"])
    assert accepted.exit_code == 0, accepted.output
    assert '"version": 2' in accepted.output
    assert runner.invoke(app, [*args, "--verdict", "accepted"]).output == accepted.output
    assert runner.invoke(app, [*args, "--verdict", "rejected"]).exit_code == 1
    assert (directory / "decisions.json").read_bytes() == original
    assert runner.invoke(app, ["verify", str(directory)]).exit_code == 0
