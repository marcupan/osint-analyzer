"""High-level semantic search: query the vector store, shape API results."""

from app.models.search import SearchResult
from app.search.vector_store import VectorStore


def search(query: str, top_k: int, store: VectorStore) -> list[SearchResult]:
    hits = store.query(query, top_k)

    return [
        SearchResult(
            document_id=hit.metadata.get("document_id", ""),
            source_uri=hit.metadata.get("source_uri", ""),
            excerpt=hit.document[:300],
            score=1.0 / (1.0 + hit.distance),  # distance → bounded (0, 1] score
        )
        for hit in hits
    ]
