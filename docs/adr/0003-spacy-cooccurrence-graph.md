# ADR 0003 — spaCy NER + co-occurrence knowledge graph

**Status:** Accepted

## Context

The product needs entities (who / what / where / when) and their relationships, built
from ingested text, cheaply and offline.

## Decision

Use spaCy `en_core_web_sm` for NER, parsing each document once and sharing the parse
between entity and relation extraction. Build relationships as sentence-level
co-occurrence and store them in an in-memory `networkx` DiGraph keyed by normalized
entity label, so the same entity across documents merges into one node (salience and
edge weight accumulate).

## Consequences

- Fast, offline, no LLM cost for extraction.
- Cross-document entity merging comes free from the normalized-label key.
- Trade-offs: the generic model mislabels domain entities (e.g. "Kharkiv" → PERSON) — a
  DefTech deployment would add an `EntityRuler` or fine-tune; `co_occurs` is untyped (no
  "X attacked Y"); the graph is in-memory (lost on restart) and not thread-safe.
