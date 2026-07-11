from collections.abc import Callable

import httpx
import pytest

from app.ingestion.url_scraper import scrape_url

Handler = Callable[[httpx.Request], httpx.Response]


def _mock_client(handler: Handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_scrape_url_extracts_title_and_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        html = "<html><head><title>Test Page</title></head><body><p>Hello world</p></body></html>"
        return httpx.Response(200, text=html)

    async with _mock_client(handler) as client:
        title, text = await scrape_url("https://example.com", client=client)

    assert title == "Test Page"
    assert "Hello world" in text


async def test_scrape_url_strips_script_noise() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        html = "<html><body><script>alert(1)</script><p>Clean</p></body></html>"
        return httpx.Response(200, text=html)

    async with _mock_client(handler) as client:
        _, text = await scrape_url("https://example.com", client=client)

    assert "alert" not in text
    assert "Clean" in text


async def test_scrape_url_rejects_non_http_scheme() -> None:
    with pytest.raises(ValueError, match="scheme"):
        await scrape_url("ftp://example.com/secret")


async def test_scrape_url_raises_on_http_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    async with _mock_client(handler) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await scrape_url("https://example.com/missing", client=client)
