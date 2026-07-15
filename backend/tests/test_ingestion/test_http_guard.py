"""SSRF guard tests for ensure_http_url."""

import pytest

from app.ingestion._http import ensure_http_url


def test_allows_public_https_url() -> None:
    ensure_http_url("https://example.com/article")  # does not raise


def test_allows_public_ip() -> None:
    ensure_http_url("http://93.184.216.34/")  # a public literal IP is fine


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/secret",
        "file:///etc/passwd",
        "gopher://example.com",
    ],
)
def test_rejects_non_http_scheme(url: str) -> None:
    with pytest.raises(ValueError, match="scheme"):
        ensure_http_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000/",
        "http://127.0.0.1/",
        "http://169.254.169.254/latest/meta-data/",  # cloud metadata endpoint
        "http://10.0.0.5/internal",
        "http://192.168.1.1/",
        "http://[::1]/",  # IPv6 loopback
    ],
)
def test_rejects_internal_targets(url: str) -> None:
    with pytest.raises(ValueError, match="Refusing to fetch"):
        ensure_http_url(url)
