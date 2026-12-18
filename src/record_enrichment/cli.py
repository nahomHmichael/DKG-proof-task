import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import typer
from bs4 import BeautifulSoup

from .artifacts import ArtifactStore
from .providers.replay import ReplayProvider
from .seed import load_seed
from .validation import decide, normalize

app = typer.Typer(no_args_is_help=True)


@app.command()
def run(
    input_path: Path = typer.Option(..., "--input"),
    replay: Path = typer.Option(...),
    output: Path = typer.Option(Path(".enrichment")),
    resume: str | None = typer.Option(None, "--resume"),
) -> None:
    """Run enrichment offline using synthetic or recorded fixtures."""
    provider = ReplayProvider(replay)
    records = load_seed(input_path)
    try:
        run_id = str(UUID(resume)) if resume else str(uuid4())
    except ValueError:
        raise typer.BadParameter("expected a run UUID") from None
    directory = output / run_id
    if resume and not (directory / "progress.sqlite").is_file():
        typer.echo("Run checkpoint not found", err=True)
        raise typer.Exit(1)
    artifacts = ArtifactStore(directory / "artifacts")
    hashes = {
        "input": artifacts.put(input_path.read_bytes()),
        "fixture": artifacts.put(replay.read_bytes()),
    }
    decisions = []
    clock = datetime.now(UTC)
    with closing(sqlite3.connect(directory / "runner-lock.sqlite", timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError:
            typer.echo("Run is already locked or storage is unavailable", err=True)
            raise typer.Exit(1) from None
        with closing(sqlite3.connect(directory / "progress.sqlite")) as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS identity (id INTEGER PRIMARY KEY, inputs TEXT, started_at TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            identity = json.dumps(hashes, sort_keys=True)
            db.execute(
                "INSERT OR IGNORE INTO identity VALUES (1, ?, ?)", (identity, clock.isoformat())
            )
            original, started_at = db.execute(
                "SELECT inputs, started_at FROM identity WHERE id = 1"
            ).fetchone()
            if original != identity:
                typer.echo("Run inputs changed", err=True)
                raise typer.Exit(1)
            db.commit()
            clock = datetime.fromisoformat(started_at)
            for record in records:
                checkpoint = db.execute(
                    "SELECT payload FROM records WHERE id = ?", (record.record_id,)
                ).fetchone()
                if checkpoint:
                    record_hashes, record_decisions = json.loads(checkpoint[0])
                    hashes.update(record_hashes)
                    decisions.extend(record_decisions)
                    continue
                record_hashes = {}
                record_decisions = []
                entry = provider.entries.get(record.record_id)
                if not entry or not isinstance(entry.get("html"), str):
                    typer.echo(f"Missing replay source for record {record.record_id}", err=True)
                    raise typer.Exit(1)
                raw = entry["html"]
                soup = BeautifulSoup(raw, "html.parser")
                for element in soup(["script", "style", "noscript", "form"]):
                    element.decompose()
                source = normalize(soup.get_text(" "))
                result = provider.extract(source, record_id=record.record_id)
                prefix = record.record_id
                record_hashes[f"{prefix}/raw"] = artifacts.put(raw.encode())
                record_hashes[f"{prefix}/clean"] = artifacts.put(source.encode())
                record_hashes[f"{prefix}/response"] = artifacts.put(result.raw_response)
                for decision in decide(
                    record, result.extraction, source=source, policy="v2", current_year=clock.year
                ):
                    decision.run_id = run_id
                    record_decisions.append(decision.model_dump(mode="json"))
                db.execute(
                    "INSERT INTO records VALUES (?, ?)",
                    (record.record_id, json.dumps([record_hashes, record_decisions])),
                )
                db.commit()
                hashes.update(record_hashes)
                decisions.extend(record_decisions)
        data = json.dumps(decisions, indent=2).encode()
        hashes["decisions"] = artifacts.put(data)
        (directory / "decisions.json").write_bytes(data)
        (directory / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "run_id": run_id,
                    "provider": "replay",
                    "policy": "v2",
                    "started_at": clock.isoformat(),
                    "artifacts": hashes,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        typer.echo(str(directory))


@app.command()
def verify(directory: Path) -> None:
    """Check the run's evidence and decision output against its manifest."""
    try:
        manifest = json.loads((directory / "manifest.json").read_bytes())
        hashes = manifest["artifacts"]
        artifacts = ArtifactStore(directory / "artifacts")
        errors = artifacts.verify(hashes)
        if not errors and (directory / "decisions.json").read_bytes() != artifacts.read(
            hashes["decisions"]
        ):
            errors.append("decisions.json")
    except (OSError, KeyError, ValueError, TypeError):
        errors = ["run manifest or output"]
    if errors:
        typer.echo("Verification failed: " + ", ".join(errors), err=True)
        raise typer.Exit(1)
    typer.echo("Evidence verified")


@app.command()
def review(
    directory: Path,
    record_id: str,
    field: str,
    expected_version: int = typer.Option(...),
    verdict: str = typer.Option(...),
    reviewer: str = typer.Option(...),
    reason: str = typer.Option(...),
) -> None:
    """Record an operator decision for a pending proposal."""
    from .review import review_decision

    try:
        event = review_decision(
            directory, record_id, field, expected_version, verdict, reviewer, reason
        )
    except (ValueError, sqlite3.Error) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(event))


@app.command()
def export(directory: Path) -> None:
    """Print final field values as JSON."""
    from .exports import final_values

    typer.echo(json.dumps(final_values(directory), indent=2))


@app.command()
def evaluate(directory: Path, labels: Path = typer.Option(...)) -> None:
    """Compare verified replay decisions with labeled expectations."""
    from .evaluation import evaluate as score

    try:
        report = score(directory, labels)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        typer.echo(f"Invalid run or labels: {exc}", err=True)
        raise typer.Exit(2) from None
    typer.echo(json.dumps(report, indent=2, sort_keys=True))
    if not report["passed"]:
        raise typer.Exit(1)
