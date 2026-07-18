# Architecture

OSINT Analyzer ingests open sources, extracts entities into a knowledge graph, embeds
chunks for semantic search, and generates cited analysis reports through a LangGraph
agent. The backend is a FastAPI app; the frontend is a Next.js UI.

## Data flow

```mermaid
flowchart TD
    UI["Next.js UI"] -->|POST /ingest| ING["Ingest API"]
    UI -->|POST /search| SR["Search API"]
    UI -->|POST /reports| RP["Reports API"]
    UI -->|GET /graph| GR["Graph API"]

    ING --> RD["Readers: URL / PDF / RSS / text"]
    RD --> PIPE["Pipeline: clean -> chunk -> analyze"]
    PIPE --> NER["spaCy NER + co-occurrence"]
    PIPE --> EMB["Embeddings (sentence-transformers)"]
    NER --> KG[("networkx knowledge graph")]
    EMB --> VS[("ChromaDB vector store")]

    SR --> VS
    GR --> KG
    RP --> AG["LangGraph agent: retrieve -> generate"]
    AG --> VS
    AG --> LLM["LLM (stub / OpenAI) + grounded citations"]
```

## Layers and seams

| Layer      | Package          | Seam / note                                                                 |
|------------|------------------|-----------------------------------------------------------------------------|
| Ingestion  | `app/ingestion`  | readers return plain text; DI-injected pooled httpx client; SSRF-lite guard |
| Extraction | `app/extraction` | one spaCy parse → entities + relations (`analyze`)                          |
| Graph      | `app/graph`      | `networkx` singleton, cross-document accumulation, node-link JSON           |
| Search     | `app/search`     | **`VectorStore` Protocol** — ChromaDB is one implementation                 |
| Analysis   | `app/analysis`   | LangGraph agent + **`ReportLLM` Protocol** (stub / OpenAI)                  |
| API        | `app/api`        | FastAPI, DI (client / store / graph / llm), CPU work in a threadpool        |

## Design decisions

Recorded as [ADRs](adr/):

1. [Vector store behind a Protocol seam](adr/0001-vector-store-protocol-seam.md)
2. [LangGraph for the analysis agent](adr/0002-langgraph-analysis-agent.md)
3. [spaCy NER + co-occurrence graph](adr/0003-spacy-cooccurrence-graph.md)
4. [Grounded citations + LLM seam](adr/0004-grounded-citations-llm-seam.md)

## Where this architecture is headed

The layout above is single-process, single-tenant, and has no auth layer — deliberate
for an MVP, but worth being explicit about. See
[architecture-evolution.md](architecture-evolution.md) for what breaks first (with file
and line references) under 10× throughput, multi-tenancy, and a SOC2-track enterprise
customer, plus the concrete migration path and trade-offs for each.
