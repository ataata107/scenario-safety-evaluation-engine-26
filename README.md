# Scenario Safety Evaluation Engine

A small, end-to-end evaluation platform for systems that generate large volumes of
behavioral log data — the kind of problem that shows up when validating autonomous
systems before a safety-critical release. The engine ingests free-text scenario
reports (e.g. disengagements, near-misses, planner deviations), embeds them into a
vector store, clusters them to surface recurring safety-critical edge cases, and
uses an LLM to perform structured root-cause analysis over each cluster. A metrics
API exposes aggregate statistics that a release-gate CI job can check against
thresholds before allowing a build to ship.

## Why this shape

Validating a safety-critical system generates a firehose of unstructured incident
data. Turning that into a defensible, repeatable release decision requires:

- **A single source of truth** for scenario data instead of ad hoc spreadsheets.
- **Automated clustering** so the same underlying edge case isn't re-triaged by a
  human every time it recurs.
- **LLM-assisted root-cause extraction** to turn free text into structured,
  queryable fields (category, severity, contributing factors).
- **A CI-integrated evaluation gate** so regressions in edge-case rates block a
  release automatically instead of relying on manual review.

## Architecture

```
app/
  config/       # environment-driven settings
  enums/        # fixed vocabularies (severity, category, ...)
  models/       # request/response and domain schemas
  repositories/ # persistence layer (Postgres + pgvector)
  services/     # ingestion, embedding, clustering, root-cause analysis
  controllers/  # FastAPI routers (thin, no business logic)
  prompts/      # LLM prompt templates, versioned separately from code
  utils/        # small stateless helpers
```

- **API layer**: FastAPI, exposing ingestion, clustering, and metrics endpoints.
- **Storage**: PostgreSQL with the `pgvector` extension for similarity search over
  scenario embeddings.
- **LLM layer**: a swappable client (Anthropic by default) used for structured
  root-cause extraction over clustered scenarios.
- **Evaluation gate**: a CI job that runs the test suite and a metrics threshold
  check on every change, mirroring how a release-gate would block a build.

## Status

This project is being built incrementally. Current state:

- [x] Project scaffold, layered structure, and configuration
- [x] Health endpoint with a passing test
- [x] Scenario ingestion endpoint + Postgres/pgvector persistence
- [x] Embedding + similarity clustering of scenarios
- [x] LLM-based root-cause analysis over clusters
- [ ] Metrics API + CI release-gate check

## API

- `POST /scenarios` — ingest a scenario report (`description`, `category`, `severity`).
  The description is embedded at write time and the vector is persisted alongside
  the record.
- `GET /scenarios` — list ingested scenarios.
- `GET /scenarios/{id}` — fetch a single scenario by id.
- `GET /scenarios/clusters` — group ingested scenarios into recurring edge-case
  clusters by embedding similarity.
- `GET /scenarios/clusters/analysis` — same clustering, plus an LLM-generated
  structured root-cause analysis (summary, likely root cause, contributing
  factors, recommended action) for each cluster.

The controller depends on a `ScenarioRepository` abstraction (`app/repositories/scenario_repository.py`);
the production implementation persists to Postgres via SQLAlchemy, storing each
scenario's embedding in a `pgvector` column. Tests exercise the API against an
in-memory fake of that same abstraction, so the suite doesn't require a live
database.

### Embedding + clustering

`ScenarioService` depends on an `EmbeddingClient` abstraction
(`app/services/embedding_client.py`) rather than a concrete provider. The default
implementation, `LocalHashingEmbeddingClient`, is a deterministic, offline
embedding using the hashing trick (each token hashes to a dimension and sign,
summed and L2-normalized) — no network call or API key required, which keeps the
whole ingestion → clustering path runnable and testable without external
dependencies. The abstraction is swappable for a hosted embedding model in
production without touching the service or controller layers.

`ScenarioClusteringService` (`app/services/clustering_service.py`) reads every
persisted embedding and unions scenarios whose cosine similarity clears
`edge_case_similarity_threshold` (via a disjoint-set/union-find over pairs), so
recurring edge cases group together while genuinely novel reports remain
singleton clusters rather than being forced into an existing bucket.

### LLM-based root-cause analysis

`RootCauseAnalysisService` (`app/services/root_cause_service.py`) depends on a
`RootCauseAnalysisClient` abstraction (`app/services/llm_client.py`), following
the same swappable-provider pattern as the embedding client:

- `AnthropicRootCauseAnalysisClient` sends each cluster's scenario descriptions
  to an Anthropic model with a structured-JSON prompt
  (`app/prompts/root_cause_analysis.py`) and parses the response into a
  `RootCauseAnalysis` (summary, likely root cause, contributing factors,
  recommended action).
- `HeuristicRootCauseAnalysisClient` is a deterministic, offline fallback used
  when no `ANTHROPIC_API_KEY` is configured: it extracts the non-stopword
  tokens shared most often across a cluster's descriptions as an approximation
  of the common thread, so `GET /scenarios/clusters/analysis` and the test
  suite work without any external API call.

Dependency injection (`app/controllers/dependencies.py`) picks the Anthropic
client when an API key is configured and falls back to the heuristic client
otherwise, so the production and test code paths share the same interface and
controller code.

## Running locally

```bash
uv sync --extra dev
docker compose up -d          # starts Postgres with pgvector
cp .env.example .env
uv run uvicorn app.main:app --reload
```

## Testing

```bash
uv run pytest
```
