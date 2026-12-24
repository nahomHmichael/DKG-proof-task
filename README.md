# Evidence-backed organization enrichment

An operator can verify why a proposed field changed, review corrections and export the resolved values. The offline path replays synthetic model responses without credentials. It stores source snapshots by SHA-256 and checkpoints each organization in SQLite.

```mermaid
flowchart LR
  Input[Seed CSV + replay] --> Clean[Snapshot and normalize]
  Clean --> Validate[Validate field and quote]
  Validate --> Decisions
  Decisions --> Review[Operator review]
  Review --> Export[Final JSON]
  Decisions --> Score[Compare with labels]
```

## Reproduce the quality check

Use Python 3.12 and uv. Run from the repository root in PowerShell.

```powershell
uv sync --locked --python 3.12
$run = uv run --frozen enrich run --input data/sample/seed.csv --replay data/sample/replay.json
uv run --frozen enrich verify $run
uv run --frozen enrich evaluate $run --labels data/sample/labels.json
uv run --frozen enrich export $run
```

[View the sample quality report](docs/sample-quality.json). The two synthetic organizations exercise six decisions. All six matched the labels, including four abstentions. Both proposed values have exact source spans. The Canada office claim provides insufficient evidence of headquarters. These examples check policy behavior only.

Each label is an array of record ID, field, supported value (empty for abstention), action and review state. Evaluation scores the original decisions before review. Pending corrections count as proposals. Precision divides exact matches on nonempty values by proposals. Recall divides those matches by expected nonempty values. Undefined ratios are JSON null. A mismatched action, review state, value or quote span returns exit code 1. Invalid input or failed integrity checks return 2.

## Review a correction

Inspect the founding-year quote for Alder Instruments in `decisions.json`. After confirming it against the stored source, try the following on a fresh sample run.

```powershell
uv run --frozen enrich review $run a founded_year --expected-version 1 --verdict accepted --reviewer demo --reason "Confirmed founding year in source"
uv run --frozen enrich export $run
```

Repeat submissions with a stale version fail. To recover from interruption, rerun the original command with the same inputs and `--resume <run-uuid>`. Preserve the run directory for auditing. Hashes detect inconsistency with the manifest. They do not authenticate the manifest itself.

## Local operator API

Set ENRICH_OPERATOR_TOKEN to a private random value in the process environment. Start the service with `uv run --frozen uvicorn record_enrichment.api:from_environment --factory --host 127.0.0.1`. Send the token as a Bearer credential. The API supports GET /health, GET /runs/{run_id}/final-values and POST /runs/{run_id}/records/{record_id}/reviews/{field}. See [request tests](tests/test_operator_api.py).

Run `uv run --frozen pytest -q` for the offline suite. The [original proof](docs/original-proof.md) describes a separate live script and its historical results. Keep the original data and run artifacts private pending publication review.

## Browser review console

Run `uv run --frozen python console.py` and open http://127.0.0.1:8787. Each start creates a new isolated synthetic run. Accept or reject a proposed correction with a reason. Reload to see the saved decision or export the final values as JSON. The local server issues a session token to visitors on loopback. Use on a trusted workstation only.

For fresh extraction from the same two synthetic HTML samples, pass `--model MODEL_NAME` with an installed Ollama model supporting structured output on 127.0.0.1 port 11434. The console captures and validates the model responses, then replays them through the policy engine. No external websites are fetched. Local model outputs can differ from the regression fixture.
