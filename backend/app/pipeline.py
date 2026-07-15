"""End-to-end ingestion pipeline: one document → knowledge graph + vector store.

Wires the layers (clean → chunk → analyze → graph + embed) so the routes stay
thin and the orchestration lives in one place.
"""

from app.core.config import settings
from app.extraction.analyze import analyze
from app.graph.knowledge_graph import KnowledgeGraph
from app.ingestion.text_cleaner import chunk_text, clean_text
from app.models.document import Document, IngestedDoc
from app.search.vector_store import VectorStore


def process_document(doc: Document, graph: KnowledgeGraph, store: VectorStore) -> IngestedDoc:
    """Clean, chunk, extract, and persist one document into the graph and store."""

    cleaned = clean_text(doc.raw_content)
    chunks = chunk_text(cleaned, settings.chunk_size, settings.chunk_overlap)

    entities, relations = analyze(cleaned, doc.id)
    graph.add_entities(entities)
    graph.add_relations(relations)

    if chunks:
        # Stable per-document chunk ids → re-ingesting a document upserts (overwrites)
        # its chunks instead of duplicating them.
        ids = [f"{doc.id}:{i}" for i in range(len(chunks))]
        metadata = {
            "document_id": str(doc.id),
            "source_uri": doc.source_uri,
            "title": doc.title,
        }
        store.add(ids=ids, documents=chunks, metadatas=[metadata] * len(chunks))

    return IngestedDoc(
        document_id=doc.id,
        title=doc.title,
        chunk_count=len(chunks),
        entity_count=len(entities),
    )
