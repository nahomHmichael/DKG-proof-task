import json
from pathlib import Path

from typer.testing import CliRunner

from record_enrichment.cli import app


def test_quality_gate(tmp_path):
    runner = CliRunner()
    demo = runner.invoke(
        app,
        [
            "run",
            "--input",
            "data/sample/seed.csv",
            "--replay",
            "data/sample/replay.json",
            "--output",
            str(tmp_path),
        ],
    )
    assert demo.exit_code == 0
    directory = demo.stdout.strip()
    gold = Path("data/sample/labels.json")
    args = ["evaluate", directory, "--labels"]
    result = runner.invoke(app, [*args, str(gold)])
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert report["correct"] == 6
    assert report["fields"]["hq_country"]["precision"] is None
    assert report["fields"]["founded_year"]["recall"] == 1
    assert report["valid_spans"] == report["proposals"] == 2
    labels = json.loads(gold.read_bytes())
    labels[0][2] = "1999"
    changed = tmp_path / "changed.json"
    changed.write_text(json.dumps(labels))
    failed = runner.invoke(app, [*args, str(changed)])
    assert failed.exit_code == 1
    assert json.loads(failed.stdout)["correct"] == 5
    for invalid in (labels[:-1], labels + [labels[0]], []):
        changed.write_text(json.dumps(invalid))
        assert runner.invoke(app, [*args, str(changed)]).exit_code == 2
    (Path(directory) / "decisions.json").write_text("[]")
    assert runner.invoke(app, [*args, str(gold)]).exit_code == 2
