# OSINT Analyzer

Multi-source OSINT pipeline: ingest open sources → extract entities into a knowledge
graph → semantic search → **AI analysis with grounded, traceable citations**. Built to
accelerate the analyst workflow — not to "chat with documents".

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

See [docs/architecture.md](docs/architecture.md) (Mermaid diagram) and the
[decision records](docs/adr/).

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

## Tech stack

FastAPI · spaCy · networkx · ChromaDB + sentence-transformers · LangGraph · OpenAI
(optional) · Next.js 14 + react-force-graph.

## Quality gates

Backend: `ruff` · `mypy --strict` · `pytest` (73 tests). Frontend: `next lint` ·
`next build`. Both run in [CI](.github/workflows/ci.yml.disabled).

## Known limitations

- Knowledge graph is **in-memory** — accumulated state is lost on restart (persistence
  is a follow-up). Concurrent writes are serialized with a lock.
- Generic NER mislabels some domain entities; the timeline is by prominence, not
  chronology (needs date parsing).
- SSRF guard blocks non-web schemes and literal private/loopback/link-local IPs; it does
  **not** yet resolve hostnames (DNS-rebinding hardening is a follow-up).
- Graph layout centering is a pending cosmetic; two transitive frontend advisories remain.
