"""Fetches a URL and extracts clean text content."""

import httpx
from bs4 import BeautifulSoup

from app.ingestion._http import default_client, ensure_http_url

# Structural/navigation elements that carry no article text.
_NOISE_TAGS = ["script", "style", "nav", "footer", "aside", "header", "form"]


async def scrape_url(url: str, *, client: httpx.AsyncClient | None = None) -> tuple[str, str]:
    """Return (title, clean_text) from a URL.

    Fetches with httpx and extracts text with BeautifulSoup, stripping script,
    style, and navigation noise first. Only http/https is allowed (SSRF guard).
    Pass `client` to reuse a pooled AsyncClient; otherwise a throwaway is used.
    """

    ensure_http_url(url)

    owns_client = client is None
    client = client or default_client()
    try:
        response = await client.get(url)
        response.raise_for_status()
    finally:
        if owns_client:
            await client.aclose()

    soup = BeautifulSoup(response.text, "lxml")
    for tag in soup(_NOISE_TAGS):
        tag.decompose()

    title_tag = soup.title
    title = (title_tag.get_text(strip=True) if title_tag else "") or url
    text = soup.get_text(separator=" ", strip=True)

    return title, text
