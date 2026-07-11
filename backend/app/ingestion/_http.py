"""Shared async HTTP setup for the ingestion readers: client factory + URL guard.

Kept separate so `url_scraper` and `rss_reader` share one config without
depending on each other.
"""

import httpx

USER_AGENT = "OSINTAnalyzer/1.0 (+https://github.com/marcupan)"


def default_client() -> httpx.AsyncClient:
    """A throwaway AsyncClient with production-ish defaults.

    Prefer passing a pooled client from the caller; this is the fallback when a
    reader is used standalone.
    """
    return httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT},
    )


def ensure_http_url(url: str) -> None:
    """Minimal SSRF guard: allow only http/https schemes.

    Full hardening (blocking private/link-local IPs, DNS rebinding) is a
    documented follow-up — this rejects the obvious file://, ftp://, gopher://.
    """
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError(f"Unsupported URL scheme: {url!r}")
