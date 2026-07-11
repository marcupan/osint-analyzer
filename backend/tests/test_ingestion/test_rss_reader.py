from collections.abc import Callable

import httpx

from app.ingestion.rss_reader import fetch_rss_feed
from app.models.document import SourceType

Handler = Callable[[httpx.Request], httpx.Response]

_RSS = """<?xml version="1.0"?>
<rss version="2.0"><channel><title>Feed</title>
<item><title>Article One</title><link>https://example.com/1</link>
<description>Body of article one.</description></item>
<item><title>Article Two</title><link>https://example.com/2</link>
<description>Body of article two.</description></item>
</channel></rss>"""


def _mock_client(handler: Handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_rss_returns_one_document_per_entry() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=_RSS)

    async with _mock_client(handler) as client:
        docs = await fetch_rss_feed("https://example.com/feed.xml", client=client)

    assert len(docs) == 2
    assert docs[0].source_type == SourceType.RSS
    assert docs[0].title == "Article One"
    assert docs[0].source_uri == "https://example.com/1"
    assert "Body of article one" in docs[0].raw_content
