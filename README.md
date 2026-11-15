# OSINT Analyzer

Multi-source OSINT pipeline: ingest open sources → extract entities into a knowledge
graph → semantic search → **AI analysis with grounded, traceable citations**. Built to
accelerate the analyst workflow — not to "chat with documents".

Quick start: [Quick start](#quick-start) · Deploy it yourself: [Deployment](#deployment)

> DefTech-oriented portfolio project for AI Application Engineering: the shape of system
> that companies like Osavul / Griselda run in production — domain workflow + AI
> engineering + production practices.

## What it does

Paste a URL, PDF, RSS feed, or raw text, and the pipeline:

1. **Ingest** — fetch + clean + sentence-aware chunking (entities stay intact).
2. **Extract** — spaCy NER → entities + a co-occurrence knowledge graph (networkx).
3. **Embed** — chunks → local `sentence-transformers` → ChromaDB.
4. **Search** — semantic retrieval with source attribution.
5. **Analyze** — a LangGraph agent retrieves sources and writes a cited report with a
   visible **decision log**. Citations are built from the real retrieved chunks — never
   invented by the LLM.

## Architecture

See [docs/architecture.md](docs/architecture.md) (Mermaid diagram), the
[decision records](docs/adr/), and
[docs/architecture-evolution.md](docs/architecture-evolution.md) — what breaks first
at 10× throughput, multi-tenancy, and a SOC2-track customer, and the migration path
for each.

| Layer      | Seam                                                              |
|------------|-------------------------------------------------------------------|
| Search     | `VectorStore` Protocol — ChromaDB swappable for pgvector/Weaviate |
| Analysis   | LangGraph agent + `ReportLLM` Protocol (offline stub / OpenAI)    |
| Extraction | one spaCy parse → entities + relations                            |
| API        | FastAPI + dependency injection + threadpool for CPU-bound work    |

## Quick start

```bash
# backend  →  http://localhost:8000/docs
cd backend
uv venv --python 3.12 && uv pip install -e ".[dev]"
uv run python -m spacy download en_core_web_sm
uv run uvicorn app.main:app --reload

# frontend →  http://localhost:3000
cd frontend
npm install && npm run dev
```

No API key needed — the report LLM falls back to a deterministic offline stub. Set
`OPENAI_API_KEY` in `backend/.env` for real LLM analysis. Docker: `docker compose up --build`.

## Deployment

The backend is a single container; the frontend is a standard Next.js app. Both build
and run locally via Docker Compose, and the backend image is portable to any
container platform that injects a `$PORT` (Cloud Run, Railway, Fly, Render, …) with no
per-platform Dockerfile fork.

```bash
docker compose up --build
# backend  → http://localhost:8000/docs
# frontend → http://localhost:3000
```

`docker compose config` renders and validates the full merged config — useful as a
quick sanity check before pushing to any platform that consumes the same Dockerfile.

### Environment variables

| Variable             | Required            | Default                 | Notes                                                                                                                                                      |
|----------------------|---------------------|-------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `CORS_ORIGINS`       | Recommended in prod | `http://localhost:3000` | Comma-separated allowed origins for the frontend. Set to your deployed frontend's URL — the default only works for local dev.                              |
| `CHROMA_PERSIST_DIR` | No                  | `./.chroma`             | Where the vector store writes its files. Point this at a mounted volume for data to survive a restart (see trade-off below).                               |
| `OPENAI_API_KEY`     | No                  | unset                   | Enables real LLM report generation. Unset → the report agent falls back to a deterministic **offline stub** (no external calls, no cost, no key exposure). |
| `PORT`               | No                  | `8000`                  | Honoured by the container's `CMD` directly (`uvicorn ... --port ${PORT:-8000}`) — set by the platform, not by you, on Cloud Run/Railway/Fly.               |

`SPACY_MODEL`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, and `LOG_LEVEL` also exist (see
`backend/.env.example`) but have sane defaults and rarely need overriding for a demo
deploy.

### Stateless vs. persistence trade-off

The knowledge graph is **in-memory** (networkx, process-local) and ChromaDB persists to
whatever `CHROMA_PERSIST_DIR` points at. That combination means the deploy target's
storage model decides what survives a restart:

- **Ephemeral disk / scale-to-zero platforms** (e.g. Cloud Run) — cheapest for a demo
  ($0 at idle), but the graph and any local Chroma writes reset on every cold start or
  new instance. Fine for "click through the flow once," not for a persistent dataset.
- **Platforms with an attached volume** (e.g. Fly, a VM, a Kubernetes PVC) — mount
  `CHROMA_PERSIST_DIR` on that volume and Chroma survives restarts; the in-memory graph
  still resets on process restart, since it has no persistence layer of its own yet
  (tracked in [Known limitations](#known-limitations)).

Neither mode requires a code change — it's purely where you point the volume and how
long the platform keeps an instance warm.

### Security posture (read before exposing this publicly)

- **SSRF guard is on by default** for `/ingest` — it blocks non-web URL schemes and
  literal private/loopback/link-local IPs. It does **not** resolve hostnames before
  checking, so DNS-rebinding is not yet mitigated (see Known limitations).
- **No authentication or rate limiting** on any endpoint. Anyone with the URL can
  ingest, search, and trigger report generation.
- **For any public demo, deploy without `OPENAI_API_KEY` set.** With the key unset,
  report generation uses the offline stub — zero cost and zero key-exposure risk if the
  instance is hit by unexpected traffic. Only set the key on a private/short-lived
  instance you control, and never bake it into the image.

## Tech stack

FastAPI · spaCy · networkx · ChromaDB + sentence-transformers · LangGraph · OpenAI
(optional) · Next.js 14 + react-force-graph.

## Quality gates

Backend: `ruff` · `mypy --strict` · `pytest` (73 tests). Frontend: `next lint` ·
`next build`. The CI workflow is currently disabled
([`ci.yml.disabled`](.github/workflows/ci.yml.disabled)) — run the gates locally.

## Evaluation

RAG quality is measured with [ragas](https://github.com/explodinggradients/ragas), not
just eyeballed. `backend/scripts/eval_ragas.py` is a standalone harness (not a pytest
test) that runs the **real** pipeline end to end — ingest → embed → retrieve →
`OpenAIReportLLM` generation — over a fixture OSINT corpus
(`backend/scripts/fixtures/osint_eval_corpus.json`, 6 fictional reports) against 8
fixed (question, ground_truth) pairs, then scores the results with four standard RAG
metrics: `faithfulness`, `answer_relevancy`, `context_precision`, `context_recall`.

Every one of those metrics needs an LLM judge, so the harness requires
`OPENAI_API_KEY` — with no key set, it prints exactly what to set and exits rather
than fabricating or substituting scores:

```bash
cd backend
uv sync --extra dev            # ragas is a dev-only extra, not a runtime dependency
export OPENAI_API_KEY=sk-...
uv run python scripts/eval_ragas.py
```

Full methodology and results live in [docs/evaluation.md](docs/evaluation.md).

| Metric            | Mean score                                     |
|-------------------|------------------------------------------------|
| faithfulness      | **TBD** — not yet run (needs `OPENAI_API_KEY`) |
| answer_relevancy  | **TBD** — not yet run (needs `OPENAI_API_KEY`) |
| context_precision | **TBD** — not yet run (needs `OPENAI_API_KEY`) |
| context_recall    | **TBD** — not yet run (needs `OPENAI_API_KEY`) |

## Known limitations

- Knowledge graph is **in-memory** — accumulated state is lost on restart (persistence
  is a follow-up). Concurrent writes are serialized with a lock.
- Generic NER mislabels some domain entities; the timeline is by prominence, not
  chronology (needs date parsing).
- SSRF guard blocks non-web schemes and literal private/loopback/link-local IPs; it does
  **not** yet resolve hostnames (DNS-rebinding hardening is a follow-up).
- Graph layout centering is a pending cosmetic; two transitive frontend advisories remain.
