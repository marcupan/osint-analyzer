# ADR 0001 — Vector store behind a `VectorStore` Protocol

**Status:** Accepted

## Context

Semantic search needs a vector store. ChromaDB is simple and file-based, but binding
the search layer directly to it would make a future move to pgvector or Weaviate a
rewrite. The prior project (03) already demonstrated Weaviate, so 04 should show breadth
without repeating it.

## Decision

Define a `VectorStore` Protocol (`add` / `query`) and implement `ChromaVectorStore`
behind it. The search layer, pipeline, and API depend on the Protocol — never on
ChromaDB directly. Embeddings use local `sentence-transformers` (all-MiniLM-L6-v2): no
API key, works offline.

## Consequences

- Swapping to pgvector/Weaviate is a new class, not a rewrite (dependency inversion).
- Tests inject a `FakeVectorStore` — fast, no model download, no disk.
- Structural typing (Protocol) means implementations need no explicit inheritance.
- Trade-off: ChromaDB is single-node and in-file; multi-tenant/scale needs the swap.
