import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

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
) -> None:
    """Run enrichment offline using synthetic or recorded fixtures."""
    provider = ReplayProvider(replay)
    records = load_seed(input_path)
    run_id = str(uuid4())
    directory = output / run_id
    artifacts = ArtifactStore(directory / "artifacts")
    hashes = {
        "input": artifacts.put(input_path.read_bytes()),
        "fixture": artifacts.put(replay.read_bytes()),
    }
    decisions = []
    clock = datetime.now(UTC)
    for record in records:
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
        hashes[f"{prefix}/raw"] = artifacts.put(raw.encode())
        hashes[f"{prefix}/clean"] = artifacts.put(source.encode())
        hashes[f"{prefix}/response"] = artifacts.put(result.raw_response)
        for decision in decide(
            record, result.extraction, source=source, policy="v2", current_year=clock.year
        ):
            decision.run_id = run_id
            decisions.append(decision.model_dump(mode="json"))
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
