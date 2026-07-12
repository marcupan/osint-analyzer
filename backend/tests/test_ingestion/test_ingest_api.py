import asyncio
from collections.abc import Callable, Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_http_client
from app.main import app

Handler = Callable[[httpx.Request], httpx.Response]

_RSS_TWO = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Feed</title>
<item><title>One</title><link>https://ex.com/1</link><description>Body one.</description></item>
<item><title>Two</title><link>https://ex.com/2</link><description>Body two.</description></item>
</channel></rss>"""


@pytest.fixture
def make_client() -> Iterator[Callable[[Handler], TestClient]]:
    """Build a TestClient whose ingest endpoint uses a MockTransport httpx client."""
    created: list[httpx.AsyncClient] = []

    def _make(handler: Handler) -> TestClient:
        async_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        created.append(async_client)
        app.dependency_overrides[get_http_client] = lambda: async_client
        return TestClient(app)

    yield _make
    app.dependency_overrides.clear()
    for async_client in created:
        asyncio.run(async_client.aclose())


def _ok(body: str) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=body)

    return handler


def test_ingest_url(make_client: Callable[[Handler], TestClient]) -> None:
    html = "<html><head><title>Report</title></head><body><p>NATO in Kyiv.</p></body></html>"
    client = make_client(_ok(html))
    resp = client.post("/api/v1/ingest/", json={"source_type": "url", "source": "https://ex.com/a"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["source_type"] == "url"
    assert len(data["documents"]) == 1
    assert data["documents"][0]["title"] == "Report"
    assert data["total_chunks"] >= 1


def test_ingest_text(make_client: Callable[[Handler], TestClient]) -> None:
    client = make_client(_ok(""))
    resp = client.post(
        "/api/v1/ingest/",
        json={"source_type": "text", "source": "Plain text about Kyiv.", "title": "Note"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["documents"][0]["title"] == "Note"
    assert data["total_chunks"] >= 1


def test_ingest_rss_returns_multiple_documents(
    make_client: Callable[[Handler], TestClient],
) -> None:
    client = make_client(_ok(_RSS_TWO))
    resp = client.post("/api/v1/ingest/", json={"source_type": "rss", "source": "https://ex.com/f"})
    assert resp.status_code == 200
    assert len(resp.json()["documents"]) == 2


def test_ingest_url_bad_scheme_returns_400(
    make_client: Callable[[Handler], TestClient],
) -> None:
    client = make_client(_ok(""))
    resp = client.post("/api/v1/ingest/", json={"source_type": "url", "source": "ftp://evil/x"})
    assert resp.status_code == 400


def test_ingest_pdf(client: TestClient, sample_pdf_bytes: bytes) -> None:
    resp = client.post(
        "/api/v1/ingest/pdf",
        files={"file": ("s.pdf", sample_pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["source_type"] == "pdf"
    assert len(data["documents"]) == 1
    assert data["total_chunks"] >= 1
