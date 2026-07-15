"""FastAPI dependencies — shared, app-scoped resources."""

import httpx
from fastapi import Request

from app.analysis.llm import ReportLLM, default_report_llm
from app.graph.knowledge_graph import KnowledgeGraph, knowledge_graph
from app.search.vector_store import VectorStore, default_vector_store


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Return the pooled AsyncClient created in the app lifespan.

    Injecting it (rather than creating one per request) reuses the connection
    pool and lets tests override it with a MockTransport client.
    """

    client: httpx.AsyncClient = request.app.state.http_client

    return client


def get_vector_store() -> VectorStore:
    """Return the app's vector store (a lazy ChromaDB singleton).

    Injected so tests can override it with a fake store — no model or disk.
    """

    return default_vector_store()


def get_knowledge_graph() -> KnowledgeGraph:
    """Return the app's knowledge-graph singleton.

    Injected so tests can override it with a fresh graph — no shared state.
    """

    return knowledge_graph


def get_report_llm() -> ReportLLM:
    """Return the report LLM (OpenAI when a key is set, else the offline stub).

    Injected so tests can override it with the stub — no network, deterministic.
    """

    return default_report_llm()
