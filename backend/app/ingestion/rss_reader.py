"""Parses RSS/Atom feeds and returns a list of articles."""

from app.models.document import Document


async def fetch_rss_feed(feed_url: str) -> list[Document]:
    """Fetch an RSS/Atom feed and return one Document per entry.

    Uses feedparser for parsing. Each entry becomes an independent document
    so entities can be attributed to individual articles.
    """
    # TODO: Task 6
    raise NotImplementedError
