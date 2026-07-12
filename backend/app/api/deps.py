"""FastAPI dependencies — shared, app-scoped resources."""

import httpx
from fastapi import Request


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Return the pooled AsyncClient created in the app lifespan.

    Injecting it (rather than creating one per request) reuses the connection
    pool and lets tests override it with a MockTransport client.
    """
    client: httpx.AsyncClient = request.app.state.http_client
    return client
