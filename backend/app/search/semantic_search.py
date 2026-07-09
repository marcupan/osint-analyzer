"""High-level semantic search combining ChromaDB retrieval with metadata."""

from app.api.routes.search import SearchResult


async def search(query: str, top_k: int = 5) -> list[SearchResult]:
    """Search ingested documents by semantic similarity.

    Calls ChromaDB with the query text; ChromaDB uses the configured
    embedding function internally. Returns results sorted by cosine distance.
    """
    # TODO: Task 17
    raise NotImplementedError
