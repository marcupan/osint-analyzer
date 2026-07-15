"""Shared async HTTP setup for the ingestion readers: client factory + URL guard.

Kept separate so `url_scraper` and `rss_reader` share one config without
depending on each other.
"""

import ipaddress
from urllib.parse import urlparse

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
    """SSRF guard: allow only http/https to public hosts.

    Rejects non-web schemes (file://, ftp://, gopher://) and, for literal-IP or
    localhost hosts, blocks loopback / private / link-local / reserved ranges —
    notably the cloud metadata endpoint 169.254.169.254. This is a literal-IP
    guard; full DNS-rebinding protection (resolving the host, then pinning the
    socket to the checked IP) is a documented follow-up.
    """

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme: {url!r}")

    host = parsed.hostname
    if not host:
        raise ValueError(f"URL has no host: {url!r}")

    lowered = host.lower()
    if lowered == "localhost" or lowered.endswith(".localhost") or lowered.endswith(".local"):
        raise ValueError(f"Refusing to fetch internal host: {host!r}")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return  # a hostname, not a literal IP — allowed (resolution guard is a follow-up)

    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
        raise ValueError(f"Refusing to fetch private address: {host!r}")
