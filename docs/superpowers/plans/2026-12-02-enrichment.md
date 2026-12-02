# Expanded Record Enrichment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expand the existing enrichment script into the resumable, auditable reference application approved by the owner.

**Architecture:** A modular Python package shares domain services between CLI and a thin loopback API. SQLite owns transactional execution state; content-addressed filesystem artifacts preserve evidence. A single worker owns execution and bounded I/O; the model proposes values without tools or external write authority.

**Tech Stack:** Python 3.12, uv, Pydantic, SQLite, HTTPX/httpcore, BeautifulSoup, google-genai, Typer, FastAPI, pytest, ruff, optional OpenTelemetry.

**Spec:** `docs/superpowers/specs/2026-12-02-portfolio-refresh-design.md` (approved 2026-12-02).

## Global Constraints

- Python 3.12 baseline, uv lockfile, Pydantic schemas, pytest and ruff.
- Preserve INSERTED, UPDATED and LEFT_ALONE and the existing 16-column CSV export.
- Never mutate the seed or write to an external CRM/database in this version.
- No model may access tools, execute source instructions, select arbitrary destinations or commit external writes.
- Replay validates software behavior, not live model accuracy.
- Local passing checks do not imply remote CI is green.
- Preserve existing licenses; do not add a new license to material with unresolved rights.
- Keep historical inputs/outputs unmodified; newly authored synthetic data drives all demos.
- This plan implements the enrichment portion of Stage 1. Marimo and Chimera get separate repository-specific plans; Stages 2–5 remain required under the approved program design.

## Review Focus

1. CSV blank/duplicate IDs and formula-leading text: reject ambiguous IDs and offer a spreadsheet-safe export without changing canonical evidence (Tasks 1, 8).
2. Crash after provider response but before checkpoint: document possible duplicate provider calls, reserve attempts/budget conservatively, never duplicate decisions (Tasks 4, 6).
3. DNS rebinding or redirected private endpoints: enforce policy at actual connection and at every hop (Task 3).
4. Concurrent reviews/resume attempts: compare decision versions and enforce exclusive runner ownership (Tasks 4, 7).
5. Changed replay fixtures/config during resume: fingerprint immutable inputs and refuse mismatched continuation (Tasks 2, 6).

## File map and shared types

`src/record_enrichment/`: `schemas.py` typed domain records; `config.py` validated limits;
`seed.py` CSV input; `legacy.py` frozen v1 logic; `validation.py` v2 policy;
`artifacts.py` immutable content store; `state.py` SQLite/migrations/leases;
`fetch.py` restricted networking; `clean.py` HTML cleaning;
`providers/base.py`, `providers/replay.py`, `providers/gemini.py` extraction adapters;
`runner.py` checkpoint orchestration; `review.py` optimistic review decisions;
`exports.py` CSV/JSON reports; `evaluate.py` labeled metrics;
`telemetry.py` sanitized logging/spans; `cli.py` Typer; `api.py` FastAPI.

Domain models (Pydantic, extra fields forbidden):
- `SeedRecord(record_id, organization_name, domain, source_url, founded_year='', hq_country='', description='')`.
- `Extraction`: six nullable strings with the original schema's field/evidence names.
- `Decision`: original 16 export fields plus `policy_version`, `review_status`, `version`, `evidence_span`.
- `FetchResult`: URL chain, retrieval time, status, content type, raw/text artifact hashes and truncation status.
- `ProviderResult`: extraction, raw response, model, prompt/schema hash, observed usage or null.
- `RunConfig`: provider/model/policy, input selection, network limits, concurrency, domain rate, request/token budgets and price-table version.
- `RunSummary`: run ID/status, completed/failed/pending counts, observed and estimated usage separately.
Implement these models in the owning task; references below use these exact names.

### Task 1: Installable package and compatibility baseline

**Files:** create `pyproject.toml`, `uv.lock`, `.gitignore`, `src/record_enrichment/{__init__,schemas,config,seed,legacy,validation}.py`, `tests/test_legacy.py`, `tests/test_seed.py`, `tests/test_validation.py`, `tests/fixtures/legacy_decisions.csv`.

**Interfaces:** `load_seed(path: Path, selected_ids: tuple[str,...] | None = None) -> list[SeedRecord]`; `validate(field: str, value: str, evidence: str, source: str, *, policy: str, current_year: int) -> tuple[bool,str]`; `decide(record: SeedRecord, extraction: Extraction, *, policy: str, current_year: int) -> list[Decision]`. Legacy helpers keep the existing signatures in the compatibility module.

- [ ] Write tests importing the current script and freezing its 16-column output using constructed source text and fixed clock/run IDs. Assert INSERTED for empty supported values, UPDATED for differing supported values and LEFT_ALONE for absent/invalid/equal values. Include existing description/normalization quirks in v1.
- [ ] Add failing package/seed/v2 tests: duplicate and blank IDs rejected, missing required columns rejected, all input rows processed by default; v2 preserves existing descriptions, rejects unknown fields/countries and evidence absent after whitespace normalization. Assert `validate('founded_year','2027','Founded in 2027','Founded in 2027',policy='v2',current_year=2026)[0] is False`.
- [ ] Run `uv run --python 3.12 --with pytest --with beautifulsoup4 --with requests pytest tests/test_legacy.py tests/test_seed.py tests/test_validation.py`; establish baseline and observe missing-package failures before implementation.
- [ ] Implement package and typed interfaces; use pycountry for validated country names/aliases in v2. Freeze legacy behavior independently; explicitly configure policy selection and inject time for tests. Lock compatible dependencies; live SDK is an optional extra.
- [ ] Run `uv sync --all-extras`, `uv run pytest tests/test_legacy.py tests/test_seed.py tests/test_validation.py`, `uv run ruff check .`; require passing assertions and lint.
- [ ] Commit `feat: package enrichment and preserve legacy decisions`.

### Task 2: Content-addressed evidence and offline provider

**Files:** create `artifacts.py`, `providers/{__init__,base,replay}.py`, `clean.py`, `tests/test_artifacts.py`, `tests/test_replay.py`, `data/sample/{seed.csv,replay.json,labels.json}`, `scripts/generate_sample.py`.

**Interfaces:** `ArtifactStore(root: Path).put(data: bytes) -> str`, `.read(digest: str) -> bytes`, `.verify(manifest: dict) -> list[str]`; `Provider.extract(text: str, *, record_id: str) -> ProviderResult`; `ReplayProvider(fixture_path: Path)` implements Provider; `clean_html(html: str) -> str`.

- [ ] Write failing tests for identical bytes sharing a digest, tampered/missing artifact detection, interrupted temporary writes, and replay returning only fixture entries matching record and source hash. Missing or changed fixture data must fail, never synthesize an answer.
- [ ] Run `uv run pytest tests/test_artifacts.py tests/test_replay.py`; require missing implementation failures.
- [ ] Implement SHA-256 storage with atomic promotion and no replacement of differing existing bytes; validate stored hash on reads. Author synthetic sources/extractions and independent labels covering valid, missing, conflicting, invalid and injection-bearing inputs. Persist raw and cleaned sources separately.
- [ ] Run both test files and rerun sample generator twice; require identical bytes/hashes and no network use.
- [ ] Commit `feat: add immutable artifacts and deterministic replay`.

### Task 3: Restricted source fetching

**Files:** create `fetch.py`, `tests/test_fetch.py`, `.env.example`.

**Interfaces:** `SourcePolicy.check_url(url: str, declared_domain: str) -> None`; `RestrictedFetcher.fetch(url: str, declared_domain: str) -> FetchResult`; inject resolver and transport for tests, ArtifactStore for snapshots, clock/sleep for retry tests.

- [ ] Write failing tests for wrong domains, userinfo, non-HTTP schemes, unsafe ports, IPv4/IPv6 private/link-local/reserved destinations, mixed DNS answers, DNS changes between checks, redirects to forbidden sources, oversized/decompression-bomb responses and unsupported content types.
- [ ] Add transient 429/503/timeout tests with bounded attempts and capped Retry-After; assert authentication/policy failures do not retry and redirects are checked before requests occur.
- [ ] Run `uv run pytest tests/test_fetch.py`; verify failure precedes implementation.
- [ ] Implement HTTPX/httpcore transport with a verified network backend that resolves and connects to validated public IPs while retaining original Host/SNI and TLS verification. Reject all mixed public/private address results; disallow inherited proxies. Do not rely on a preflight lookup followed by ordinary hostname dialing. Defaults: HTTPS/HTTP ports 443/80 only, 3 redirects, 5s connect/20s read/60s total, 2 MiB raw and decoded limits, 3 attempts, maximum 30s retry delay, 1 request/second/domain. Inject configuration for tests.
- [ ] Run fetch unit tests and local transport integration tests with an explicitly injected test backend; require no live websites and proof that forbidden endpoints are never contacted.
- [ ] Commit `feat: enforce source and network boundaries`.

### Task 4: Durable state and exclusive execution

**Files:** create `state.py`, `tests/test_state.py`, `tests/test_recovery.py`.

**Interfaces:** `StateStore(path: Path).create_run(input_hash: str, config: RunConfig, artifact_hashes: dict) -> str`; `.claim(run_id: str, owner: str) -> bool`; `.checkpoint(run_id: str, record_id: str, stage: str, payload: dict) -> None`; `.summary(run_id: str) -> RunSummary`; `.cancel(run_id: str) -> None`. Explicit methods for attempt reservations, completion and lease heartbeat/recovery.

- [ ] Write failing tests for two competing owners, duplicate checkpoint insertion, record transaction rollback, schema migration version handling, stale lease recovery and persisted attempt/budget reservations after process failure.
- [ ] Run `uv run pytest tests/test_state.py tests/test_recovery.py`; require failure before implementation.
- [ ] Implement SQLite transactions, unique keys, foreign keys, busy timeout, schema version and lease heartbeat. Persist queued/running/completed/completed_with_errors/failed/cancelled and pending/fetched/extracted/validated/decided/failed exactly as designed. One state writer serializes updates; no unlocked JSON state files.
- [ ] Run state and recovery tests, including two real SQLite connections; require exclusive ownership and no duplicate decisions.
- [ ] Commit `feat: persist run state and recovery checkpoints`.

### Task 5: Live structured provider and bounded usage

**Files:** create `providers/gemini.py`, `tests/test_gemini.py`, `tests/test_budgets.py`; extend config/schemas/state with typed attempt/usage records.

**Interfaces:** `GeminiProvider(config: RunConfig, client: object).extract(text: str, *, record_id: str) -> ProviderResult`; `Budget.reserve(input_tokens: int, max_output_tokens: int) -> str`; `.settle(reservation_id: str, usage: dict | None) -> None`.

- [ ] Write failing SDK-mock tests for strict six-field JSON validation, missing/null fields, extra fields, invalid types, schema repair cap, unavailable usage, authentication failures and transient retries. Assert no tools are passed to the provider. Test simultaneous reservations cannot oversubscribe token/request limits.
- [ ] Run `uv run pytest tests/test_gemini.py tests/test_budgets.py` and observe failures.
- [ ] Implement current documented SDK adapter after verifying official API docs. Model name is required for live mode, not guessed. Limit source to 32,000 characters and mark truncation; max output 1,024 tokens; at most one schema retry within total attempt budget. Estimate input tokens conservatively and retain observed usage separately; unknown usage keeps reservation charged. Version price tables and label estimated cost.
- [ ] Run mocked provider/budget tests; live calls are not part of this verification.
- [ ] Commit `feat: add bounded Gemini extraction adapter`.

### Task 6: Resumable orchestrator and CLI demo

**Files:** create `runner.py`, `cli.py`, `__main__.py`, `tests/test_runner.py`, `tests/test_cli.py`; modify `enrich.py` into a documented compatibility entry point after golden tests protect it.

**Interfaces:** `Runner(store, artifacts, fetcher, provider).run(run_id: str) -> RunSummary`; CLI `enrich run --input PATH --replay PATH`, `enrich resume RUN_ID`, `enrich status RUN_ID`, `enrich cancel RUN_ID`, `enrich verify RUN_ID`.

- [ ] Write failing end-to-end tests for mixed success/failure, cancellation, interrupted resume, concurrent domain limits and crashes before/after every artifact/checkpoint boundary. Assert stable run identity, completed records not reprocessed, changed input/config refused and no duplicated field decisions.
- [ ] Run `uv run pytest tests/test_runner.py tests/test_cli.py` and confirm failure.
- [ ] Implement bounded I/O (default concurrency 4, configurable), serialized state writes and conservative attempt reservation. Hash input/config/provider/prompt/schema/policy/code identities before work. Save versioned per-run manifests atomically; exit 0 clean, 2 partial record errors, 1 fatal/configuration error. Replay bypasses networking completely.
- [ ] Run all current tests plus offline CLI demo and artifact verification with network disabled. Document that an uncheckpointed remote response can require another paid call.
- [ ] Commit `feat: orchestrate resumable offline enrichment runs`.

### Task 7: Human review and operator API

**Files:** create `review.py`, `api.py`, `tests/test_review.py`, `tests/test_api.py`; extend CLI with `worker`, `serve`, `review` and queue commands.

**Interfaces:** `review_decision(store, run_id: str, record_id: str, field: str, expected_version: int, verdict: str, reviewer: str, reason: str) -> Decision`; `create_app(store, artifacts, token: str) -> FastAPI`.

- [ ] Write failing tests: updates pending by default, inserts policy-controlled, reviewer/reason required, stale version returns conflict, repeated identical review is idempotent, conflicting review rejected. Assert exports cannot apply pending/rejected proposals.
- [ ] Add API tests for missing/wrong bearer tokens, malformed records, request limits, arbitrary filesystem paths, secret/path leakage and forbidden cross-origin requests; POST /runs queues durable work without executing inside HTTP request/background task.
- [ ] Run `uv run pytest tests/test_review.py tests/test_api.py`; confirm failure.
- [ ] Implement /health, /ready, POST/GET /runs, GET /runs/{id}, POST cancel/resume, GET record evidence, POST reviews and GET exports. Bind CLI server to 127.0.0.1; no wildcard CORS; 1 MiB request limit and validated record payloads. Worker claims queued runs using Task 4 leases. Review status is separate from legacy action.
- [ ] Run API integration with an explicit worker; submit, finish, review and export a replay run. Test unauthorized and conflicting requests as well as cancellation/resume.
- [ ] Commit `feat: add audited review and operator API`.

### Task 8: Evaluation, exports and observability

**Files:** create `exports.py`, `evaluate.py`, `telemetry.py`, `tests/test_exports.py`, `tests/test_evaluate.py`, `tests/test_telemetry.py`, `scripts/benchmark.py`.

**Interfaces:** `export_run(store, run_id: str, output: Path, *, format: str, spreadsheet_safe: bool=False) -> Path`; `evaluate(decisions: list[Decision], labels: dict) -> dict`; CLI `enrich evaluate`, `enrich export`, `enrich audit`.

- [ ] Write failing metric tests with hand-computed TP/FP/FN, abstention, precision/recall and zero-denominator null handling; rejected/absent proposals count as abstentions, wrong proposals as FP plus FN when truth exists. Test spreadsheet formula safety as opt-in while canonical CSV remains unchanged.
- [ ] Add tests proving logs/spans exclude keys, query strings, raw sources/prompts/responses and internal paths; unknown usage remains unknown. Manifest/label hashes must accompany metrics.
- [ ] Run the three new test files and observe failures.
- [ ] Implement canonical 16-column CSV, richer JSON, final-values export and audit report; report per-field/evidence/decision metrics, review rates, retries, stage timings and observed vs estimated usage. Add structured logs and optional OTel spans with pinned conventions. Benchmark 20,000 generated synthetic records and injected recovery; capture hardware, wall time, peak memory and throughput without live calls.
- [ ] Run tests, evaluation and benchmark; save actual report outputs with reproducible command and input hashes. Do not convert replay scores into live model-quality claims.
- [ ] Commit `feat: report enrichment quality and operational evidence`.

### Task 9: Reproducibility, delivery and full verification

**Files:** create `Dockerfile`, `.dockerignore`, `Makefile`, `.github/workflows/ci.yml`, `docs/{architecture,threat-model,runbook,evaluation,compatibility}.md`; rewrite `README.md`; add sample outputs under `docs/examples/`.

- [ ] Add packaging/import and installed-CLI smoke tests; assert the documented offline path works in a fresh temporary directory and distribution includes required resources.
- [ ] Run smoke tests before adjusting packaging and confirm any failure is understood.
- [ ] Implement locked installs, lint/tests/build CI and tested container entry points. Document backup/restore, lease recovery, bounded retention dry-run, model/policy versioning, v1/v2 changes, source rights, limitations and external verification gaps. Preserve attribution and original artifacts; no remote rename/publication/license grant.
- [ ] Run `uv sync --frozen --all-extras`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest`, `uv build`, clean installed CLI demo, operator-worker demo, artifact verification, evaluation and Docker build/run. Record each result; unavailable Docker remains an open acceptance gate, not a pass.
- [ ] Conduct branch review against the approved spec and fix findings with regression tests. Verify remote CI only after an authorized push; do not label local checks remote success.
- [ ] Commit `docs: publish reproducible enrichment demo and runbook` locally; report completed gates and any outstanding external prerequisites. Continue Stage 1 with separate Marimo and Chimera plans.

## Self-review

Coverage: compatibility and schemas (1); immutable evidence/replay (2); source boundaries
(3); durability (4); model/usage control (5); lifecycle (6); review/API (7); metrics,
telemetry and benchmark (8); packaging, security/runbook and verified delivery (9).
Shared type and signature references checked. Each review-focus condition is assigned
to tests in its owning task. No live/provider-scale or production-readiness claim is
accepted solely from deterministic fixtures. This plan does not mark any task done.
