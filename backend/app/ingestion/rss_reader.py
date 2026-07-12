"""Parses RSS/Atom feeds and returns a list of articles."""

import feedparser
import httpx

from app.ingestion._html import html_to_text
from app.ingestion._http import default_client, ensure_http_url
from app.models.document import Document, SourceType


async def fetch_rss_feed(
        feed_url: str, *, client: httpx.AsyncClient | None = None
) -> list[Document]:
    """Fetch an RSS/Atom feed and return one Document per entry.

    Fetches the feed body with httpx (mockable/poolable), then parses with
    feedparser. Each entry becomes an independent Document so entities can be
    attributed to individual articles.
    """

    ensure_http_url(feed_url)

    owns_client = client is None
    client = client or default_client()

    try:
        response = await client.get(feed_url)
        response.raise_for_status()
    finally:
        if owns_client:
            await client.aclose()

    feed = feedparser.parse(response.text)
    documents: list[Document] = []

    for entry in feed.entries:
        raw = entry.get("summary") or entry.get("description") or ""
        content = html_to_text(raw)  # RSS descriptions often carry HTML markup
        documents.append(
            Document(
                source_type=SourceType.RSS,
                source_uri=entry.get("link", feed_url),
                title=entry.get("title", ""),
                raw_content=content,
            )
        )

    return documents
