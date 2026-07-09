"""Fetches a URL and extracts clean text content."""


async def scrape_url(url: str) -> tuple[str, str]:
    """Return (title, clean_text) from a URL.

    Uses httpx for async HTTP and BeautifulSoup for HTML parsing.
    Strips scripts, styles, and navigation noise before extracting text.
    """
    # TODO: Task 4
    raise NotImplementedError
