"""Small, dependency-free helpers shared across the backend."""

from urllib.parse import urlparse


def is_valid_url(url: str) -> bool:
    """Return True if `url` is a well-formed http(s) URL with a host.

    Deliberately conservative: we only accept http/https schemes since
    those are the only ones an HTTP client (httpx) can fetch.
    """
    try:
        parsed = urlparse(url)
    except ValueError:
        return False

    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc:
        return False
    # Reject things like "http://" or "https:///path" with no real host
    if "." not in parsed.netloc and parsed.netloc != "localhost":
        return False

    return True


def normalize_url(url: str) -> str:
    """Trim surrounding whitespace; callers are responsible for validation."""
    return url.strip()
