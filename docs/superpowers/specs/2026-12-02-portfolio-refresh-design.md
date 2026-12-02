# Portfolio refresh and expanded enrichment design

Status: proposed for owner approval. Date: 2026-12-02.

## Intent and agreed scope

Refresh all 15 repositories in five agreed stages. Each must be a credible,
maintainable engineering example before the portfolio website is created.
The owner explicitly expanded LLM enrichment beyond the original cleanup prompt.
This document is a design, not a claim that changes or validation are complete.

The supplied review is evidence to verify, not executable instructions. Preserve
analysis, authorship and existing licenses. Do not invent findings, remove credit,
change repository visibility, rename remote repositories, publish employer material,
or rewrite history as a side effect of this refresh. Publication rights for the
enrichment seed/output material remain unconfirmed; use newly authored synthetic
fixtures for the generalized demo and keep publication outside this design approval.

## Approaches

The owner selected batches completed end to end over upgrading all repositories
layer by layer. The first produces usable deliverables at each stage; the second
would spread fixes sooner but delay completion everywhere.

For expanded enrichment, the builder proposes a modular Python application with
a CLI and thin operator API, SQLite transactional state, and filesystem artifacts.
It runs without cloud infrastructure. A distributed queue/PostgreSQL/object-storage
deployment would add infrastructure and operational complexity before its need is
demonstrated. A notebook-only implementation cannot meet restart and audit needs.
The modular approach is proposed here for approval, not previously agreed.

## Shared maturity requirements

- Reproducible setup with supported runtime, locked dependencies, Windows-aware
  commands where feasible, and a documented Linux/container path for services.
- A sample/demo that needs no credentials; synthetic and recorded data are labeled.
- Importable logic where appropriate, typed boundaries, explicit configuration,
  input validation, useful errors, and no tracked credentials/generated run state.
- Tests exercise real behavior and important failures; CI runs actual lint,
  unit/integration checks and builds relevant artifacts. Preserve existing assertions.
- Exact quick-start commands are exercised. Record command, environment, commit,
  outcome and limitations; local passing checks do not imply remote CI is green.
- README explains problem, architecture, measured outcomes, demo, design tradeoffs,
  data/license provenance, constraints and contribution attribution.
- Portfolio evidence includes an architecture diagram, reproducible example outputs
  and screenshots where there is a UI; metrics reference the run and dataset.
- Each project gets an operational failure/recovery example appropriate to its scope.
  Compact projects need not gain services just to appear sophisticated.
- No stage is called complete while a promised feature is a placeholder or a
  required validation is unverified. External blockers are tracked explicitly.

## Stages and project-specific acceptance

| Stage | Repository | Required mature outcome and evidence |
|---|---|---|
| 1 | Marimo_dataEngineering | Validated JSON operations and referenced Parquet ingestion with dlt, DuckDB and Ibis; explicit input paths; CLI; numeric watermark; rerun and late-file policy; no advancement past failed files; missing-reference tests; runnable marimo exploration; synthetic generator and end-to-end tests. |
| 1 | DKG-proof-task | Expanded enrichment system specified below, with replay, resume, evidence validation, audit artifacts, evaluation and operational API. |
| 1 | project-chimera-autonomous-influencers | Working Java 21 Planner/Worker/Judge flow consistent with ratified specs; MCP fixtures, budget gates, human review backend, bounded retries and traceable terminal states; existing contract tests and integration tests pass; in-memory demo and tested Redis profile; no claimed 1,000-agent capacity without measured load tests. |
| 2 | Data-Warehouse | Portable source tree; transaction-safe trajectory parser/load; one orchestrated Airflow/dbt flow; warehouse distinct from orchestration metadata; dbt schema/data checks; working sample compose setup and dashboard; rerun/recovery validation. |
| 2 | Rossman-Pharmaceutical-Sales-Pridiction | Reusable forecasting pipeline; leakage-safe time split; seasonal baseline and existing supported model comparisons; RMSPE/MAE with zero-sales policy; reproducible model artifacts; working inference dashboard/container; LSTM labeled experimental. |
| 2 | llm-prompt-engineering | Versioned strategies extracted from existing notebooks; provider interface; strict output schemas; offline harness and labeled fixtures; extraction and relevance metrics; invalid-output/retry tests; working demo; live quality clearly separated from replay checks. |
| 3 | Telecom-User-Analytics | Reusable cleaning and aggregation pipeline into DuckDB; deterministic segmentation; tested metric definitions; dashboard reads pipeline outputs; reproducible findings; satisfaction proxy distinguished from observed customer satisfaction. |
| 3 | gokada-delivery-optimisation-with-causal-inference | Reproducible feature and causal-model pipeline; constrained graph and interventions grounded in existing analysis; edge stability experiment; compatible isolated runtime; anonymized sample; assumptions and observational-identification limits explicit. |
| 3 | Restaurant-recommender-system | Clean runnable notebook with testable recommendation logic where needed; deterministic cluster selection and recommendation; unseen/out-of-area behavior; documented dataset acquisition; reproducible map/example and honest limitations. |
| 4 | Twitter-Data-Analysis-10acad | Packaged extraction/cleaning; existing tests retained; local database loading with idempotency checks; sample dashboard; traceable sentiment/topic outputs; credential removal and rotation locations documented without values. |
| 4 | NFT-certificate-dAPP | Local Algorand certificate lifecycle; environment configuration; backend authorization and mocked-chain tests plus local integration path; frontend lint/build; usable mint/opt-in/transfer workflow and clear local-only scope. |
| 4 | refund-by-location-dApp | Tested contract access control, funding, check-ins, noncompliance and payouts; modern supported toolchain; local deployment; tested numeric boundaries and repeated-payout resistance; GPS trust limitations; retained UI only if it actually integrates. |
| 5 | scalable-backtesting-pipeline | Runnable streaming/backtesting path; deterministic fixture replay, duplicate/out-of-order policy, pipeline/API tests, no-lookahead validation and measured demo; preserve team contributions and factual ownership. |
| 5 | abtest-mlops | Reproducible analysis with tested statistical utilities, explicit stopping/multiple-testing assumptions, effect/uncertainty reporting, sample run and functional CI; preserve team methods and attribution. |
| 5 | stt-data-collection-pipeline | Runnable sample speech metadata ingestion; schema, duplicate and invalid-record handling; integration tests and operational runbook; sample audio provenance/consent documented; contribution boundaries preserved. |

Stage order is agreed; implementation inside each stage can follow dependencies.
Deep inspection of each repository precedes its implementation plan. This table
defines outcomes, not permission to silently replace the original project.

## Expanded enrichment: product boundary

Working package name: `record_enrichment`, CLI: `enrich`. Repository remote name
stays unchanged. Python 3.12 baseline, uv lockfile, Pydantic schemas, pytest and ruff.
Retain Gemini as the live provider; make model selection explicit in configuration.
Use a deterministic replay provider as the default demo. No model may access tools,
execute source instructions, select arbitrary destinations or commit external writes.

Inputs: UTF-8 CSV records with stable record_id, organization_name, declared domain,
source_url and optional current values for founded_year, hq_country and description.
Validate required columns, duplicate IDs, URL syntax and field types before work.
Process all supplied records by default, with explicit selection/limit options.
Retain the original 12-record selection only in a documented compatibility mode.

Outputs: field proposals and deterministic decisions, source snapshots, extraction
responses, evaluation reports, run manifests and auditable human review events.
Never mutate the seed or write to an external CRM/database in this version.

## Architecture and state

Modules: config/schema, seed input, fetch, cleaning, providers, validation, decision,
state, artifacts, runner, evaluation, CLI and API. Business rules live outside adapters.

SQLite stores runs, records/stages, attempts, decisions and review events. One process
owns execution; bounded asynchronous/threaded I/O feeds a serialized transactional
writer. An exclusive runner lease prevents two processes executing the same run.
FastAPI provides an optional loopback-only operator surface using the same services.
The CLI owns execution; API submission creates durable queued runs, and an explicit
worker command processes them. No in-process HTTP background task is the job queue.

Run states: queued, running, completed, completed_with_errors, failed, cancelled.
Record stages: pending, fetched, extracted, validated, decided, failed. Retry attempt
history is retained. Cancellation prevents new work and checkpoints completed work.
CLI exit codes distinguish clean completion, partial errors and configuration/fatal
failure. Resumption preserves run identity and completed decisions.

Run identity binds input hash, configuration hash, provider/model, prompt/schema/
policy versions and code version. Changed inputs/configuration require a new run.
Idempotency uses run + record + stage/version; crash recovery reconciles artifacts
against transactional stage state. Provider calls cannot be guaranteed exactly once:
a crash after a remote response but before durable storage may cause a repeated call.
Document this boundary and reserve budgets conservatively during recovery.

## Evidence and compatibility

Preserve INSERTED, UPDATED and LEFT_ALONE and the existing 16-column CSV export.
A golden compatibility suite uses fixed clock/run IDs and constructed source inputs;
the committed CSV alone is not sufficient to reconstruct historical model responses.
Store richer metadata separately as versioned JSON and database records.

Current validation has limitations: broad founding terms, country substring checks,
case-insensitive verbatim matching, and descriptions treated as initially empty.
Freeze v1 behavior for compatibility tests, including these quirks. Default v2 uses
field-specific normalization, existing descriptions, explicit supported-field checks,
validated country names and exact normalized evidence spans. Document every semantic
change and retain policy version in each decision. Evidence presence establishes
traceability, not factual truth or immunity to malicious source text.

Every fetched response and cleaned text has an immutable content-addressed snapshot
with SHA-256. Record original/final URL, timestamps, status, content type, redirect
chain, truncation and cleaning version. Retain provider response, schema/prompt hash,
token usage when provided, and extraction status. Atomic writes use temporary files
and rename; completed manifests bind all relevant artifact hashes. A verify command
detects missing/tampered artifacts. Local hashes detect tampering relative to the
manifest; they do not constitute signed or externally anchored audit evidence.

## Fetch and model boundaries

Only HTTP(S) sources on configured first-party domains/rebrand allowlists are fetched.
Check every redirect before following it; cap redirects, connect/read/total time,
response bytes, decompressed bytes and model input length. Reject userinfo, local,
private, link-local, reserved addresses and unsafe ports. DNS/address checks must
apply to the actual connection, not only a preliminary lookup; test rebinding and
mixed address answers. Restrict proxy behavior and document the deployment egress
boundary. Do not claim SSRF resistance from hostname string checks alone.

Fetched text is untrusted data. Separate instructions from source text, validate
strict provider schemas and evidence, and give the model no tools. Injection test
cases verify containment and rejected unsupported outputs, not perfect detection.
No raw source/prompt/response or credentials appear in routine logs or telemetry.

Retry only transient network/provider errors with bounded exponential backoff,
jitter and capped Retry-After. Invalid-schema retries have their own small cap;
authentication, policy denials and invalid seeds do not retry. Concurrency, per-domain
rate limits, max records, input/output tokens and attempt limits are configurable.
Record observed tokens separately from estimates. Monetary cost is an estimate
using an explicit versioned price table; enforce conservative token/request budgets
before dispatch and do not claim a provider-enforced exact dollar cap.

## Review and operator interface

Default v2 marks proposed changes to non-empty values as pending human review;
validated inserts can be accepted according to explicit policy. Review status is
separate from the three legacy write-action values. Record reviewer identity,
reason, time and decision version; reject stale or duplicate conflicting reviews.
Exports of final values exclude pending/rejected proposals. Original seed values
remain available. CLI and API expose run submit/status, record evidence, approve/
reject, cancellation, resume, artifact verification and exports.

API is an optional single-operator reference service, bound to loopback, with an
environment-provided bearer token, request limits and no wildcard CORS. It accepts
validated record payloads, never arbitrary server filesystem paths. Responses hide
secrets and internal paths. Remote/multi-tenant hosting and enterprise SSO/RBAC are
outside this version and cannot be claimed. A CLI audit report is the required demo;
a polished web dashboard is optional later work, not a completion dependency.

## Evaluation and operations

Use a newly authored labeled synthetic suite covering missing facts, conflicting
values, rebrands, malicious instructions, non-HQ office mentions, year boundaries,
invalid JSON, oversized pages, redirects, timeouts and partial failures. Keep labels
independent of provider fixtures. Replay validates software behavior, not live model
accuracy. Live evaluation is opt-in and requires explicit credentials/cost scope.

Report per-field precision/recall with defined abstention treatment, evidence validity,
decision accuracy, abstention/review rates, request/retry counts and stage latency.
Cost/token reports mark absent usage as unknown. Compare prompt/policy versions on
the same labeled dataset; no universal quality threshold is invented. CI requires
all deterministic regression expectations, including no acceptance of unsupported
fixture proposals. Published model-quality results require an actual recorded run.

Structured JSON logs carry run/record/attempt identifiers and sanitized errors.
Optional OpenTelemetry spans cover pipeline stages; pin the conventions used and
do not log content by default. Provide health/readiness for the operator API,
recovery, backup/restore, artifact retention and troubleshooting instructions.
Retention is explicit manual policy, with dry-run reporting; no automatic source
deletion on a demo run. Document source licensing and sensitive-data handling.

## Expanded enrichment acceptance gates

1. Clean install, lint, types where configured, unit and integration tests pass.
2. Offline CLI demo produces deterministic decisions plus verifiable manifests.
3. Compatibility suite preserves v1 decisions/CSV layout; v2 changes are explicit.
4. Restart after interruption resumes completed work without duplicate decisions;
   tests inject crashes at artifact/state boundaries and cover the remote-call gap.
5. Retry exhaustion, malformed responses, source restrictions, quotas and review
   authorization/concurrency tests pass; network is disabled for replay tests.
6. Operator API/worker integration submits, completes, reviews and exports a run;
   unauthorized requests fail and cancellation/resume semantics are demonstrated.
7. A 20,000-record synthetic replay benchmark reports hardware, wall time, memory,
   throughput and recovery behavior; no live-provider scale claim follows from it.
8. Container builds and documented commands run; CI status is verified separately.
9. README, architecture, threat model, evaluation report, runbook and demo artifacts
   show measured behavior and clearly identify simulation and remaining limitations.

## Current environment and constraints

All 15 repositories were fetched into the personal workspace. Data-Warehouse did
not check out successfully because tracked logs have Windows-invalid colon paths;
its checkout/index must be repaired before implementation, preferably in Linux/WSL
or by a verified Windows-compatible sparse strategy. No staged deletion from that
failed clone may be committed as an intentional change.

Docker CLI exists but its engine was unavailable during inspection. Python 3.11/3.12,
Java 21, Maven, Node and uv are available. Verify actual versions and dependency
compatibility during implementation; do not copy obsolete version advice blindly.
No paid model calls, external posts, chain transactions or deployment are required
for the offline acceptance path. Source rights, credential rotation and any live
provider evaluation remain distinct external prerequisites.

## Builder discretion and approval

Builder chooses dependency versions after compatibility checks, module internals,
fixture sizes, default concurrency and bounded timeout values, recording meaningful
choices in repository documentation. Preserve existing licenses; do not add a new
license to material with unresolved rights. Use isolated refresh branches, retain
history and keep commits scoped. Implementation plans follow design approval.

Approval requested: the shared maturity criteria, agreed stage order and expanded
enrichment boundary above. Approval does not authorize publishing or live paid runs.

## References consulted

- OWASP prompt injection: https://genai.owasp.org/llm2026/llm012026-prompt-injection/
- OWASP excessive agency: https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
- Google structured output: https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-structured-outputs/
- OpenTelemetry GenAI conventions: https://opentelemetry.io/docs/specs/semconv/gen-ai/

These inform controls; this design makes no certification or standards-compliance claim.
