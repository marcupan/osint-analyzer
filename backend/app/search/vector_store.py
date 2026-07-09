"""ChromaDB wrapper — add chunks and retrieve by similarity."""

from typing import Any

import chromadb
from chromadb.api import ClientAPI

from app.core.config import settings


def get_chroma_client() -> ClientAPI:
    """Return a persistent ChromaDB client.

    Persists to disk so embeddings survive server restarts.
    A single 'documents' collection stores all ingested chunks.
    """
    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


def add_chunks(
    chunks: list[str],
    chunk_ids: list[str],
    metadatas: list[dict[str, Any]],
) -> None:
    # TODO: Task 15-16
    raise NotImplementedError


def query_chunks(query_text: str, n_results: int = 5) -> list[dict[str, Any]]:
    # TODO: Task 17
    raise NotImplementedError
