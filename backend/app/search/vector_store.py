"""Vector store abstraction + a ChromaDB implementation.

`VectorStore` is a Protocol so the search layer depends on the seam, not on
ChromaDB — swapping to pgvector/Weaviate later is a new class, not a rewrite.
"""

from typing import Any, Protocol

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from pydantic import BaseModel

from app.core.config import settings

_COLLECTION = "documents"
_EMBED_MODEL = "all-MiniLM-L6-v2"


class SearchHit(BaseModel):
    """A raw store hit — distance-based (lower is closer)."""

    id: str
    document: str
    metadata: dict[str, str]
    distance: float


class VectorStore(Protocol):
    """The seam: any store with add + query can back semantic search."""

    def add(
            self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]
    ) -> None: ...

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]: ...


class ChromaVectorStore:
    """ChromaDB-backed store with local sentence-transformers embeddings."""

    def __init__(self, persist_dir: str | None = None) -> None:
        client = chromadb.PersistentClient(path=persist_dir or settings.chroma_persist_dir)
        # chromadb's EmbeddingFunction Protocol types a broader input than ST declares; the
        # ST function works at runtime (verified), so we widen at this boundary.
        embed: Any = SentenceTransformerEmbeddingFunction(model_name=_EMBED_MODEL)
        self._collection = client.get_or_create_collection(_COLLECTION, embedding_function=embed)

    def add(self, ids: list[str], documents: list[str], metadatas: list[dict[str, str]]) -> None:
        if not ids:
            return
        # str-only dicts are valid chromadb metadata at runtime, but list-invariance vs the
        # broader typed Metadata (int/float/bool) rejects them, so widen at the boundary.
        payload: Any = metadatas
        self._collection.upsert(ids=ids, documents=documents, metadatas=payload)

    def query(self, text: str, top_k: int = 5) -> list[SearchHit]:
        res = self._collection.query(query_texts=[text], n_results=top_k)
        ids = res["ids"][0]
        documents = (res["documents"] or [[]])[0]
        metadatas = (res["metadatas"] or [[]])[0]
        distances = (res["distances"] or [[]])[0]

        return [
            SearchHit(
                id=ids[i],
                document=documents[i],
                metadata={str(k): str(v) for k, v in (metadatas[i] or {}).items()},
                distance=float(distances[i]),
            )
            for i in range(len(ids))
        ]


# Lazy singleton — build (and load the embedding model) only on first use.
_default: VectorStore | None = None


def default_vector_store() -> VectorStore:
    global _default

    if _default is None:
        _default = ChromaVectorStore()

    return _default
