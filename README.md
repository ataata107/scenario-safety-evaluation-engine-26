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
- [ ] Embedding + similarity clustering of scenarios
- [ ] LLM-based root-cause analysis over clusters
- [ ] Metrics API + CI release-gate check

## API

- `POST /scenarios` — ingest a scenario report (`description`, `category`, `severity`).
- `GET /scenarios` — list ingested scenarios.
- `GET /scenarios/{id}` — fetch a single scenario by id.

The controller depends on a `ScenarioRepository` abstraction (`app/repositories/scenario_repository.py`);
the production implementation persists to Postgres via SQLAlchemy, reserving an
`embedding` column (via `pgvector`) for the clustering step that comes next. Tests
exercise the API against an in-memory fake of that same abstraction, so the
suite doesn't require a live database.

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
