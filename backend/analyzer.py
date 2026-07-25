"""Core auditing logic: fetch a page, time it, and extract signals from it."""

import re
import time
from dataclasses import dataclass
from typing import Optional

import httpx
from bs4 import BeautifulSoup

REQUEST_TIMEOUT_SECONDS = 10.0
MAX_REDIRECTS = 5
USER_AGENT = "PagePulse/1.0 (+https://github.com/; site auditor bot)"


class PagePulseError(Exception):
    """Base class for all auditing failures. Carries an HTTP status to return."""

    status_code = 500
    message = "Unexpected error"

    def __init__(self, message: Optional[str] = None):
        super().__init__(message or self.message)
        if message:
            self.message = message


class InvalidURLError(PagePulseError):
    status_code = 400
    message = "Invalid URL"


class TimeoutError_(PagePulseError):
    status_code = 504
    message = "Request timed out"


class NotHTMLError(PagePulseError):
    status_code = 415
    message = "Content is not HTML"


class UnreachableError(PagePulseError):
    status_code = 502
    message = "Unable to connect"


@dataclass
class AuditResult:
    url: str
    status: int
    response_time_ms: int
    title: Optional[str]
    meta_description: Optional[str]
    h1_count: int
    missing_alt_images: int
    word_count: int


async def fetch_page(url: str) -> tuple[httpx.Response, int]:
    """Fetch `url`, returning the response and elapsed time in milliseconds.

    Raises TimeoutError_ or UnreachableError on network-level failures.
    """
    headers = {"User-Agent": USER_AGENT}
    started = time.perf_counter()
    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
            max_redirects=MAX_REDIRECTS,
            headers=headers,
        ) as client:
            response = await client.get(url)
    except httpx.TimeoutException:
        raise TimeoutError_()
    except (httpx.ConnectError, httpx.ConnectTimeout):
        raise UnreachableError()
    except httpx.TooManyRedirects:
        raise UnreachableError("Too many redirects")
    except httpx.HTTPError:
        raise UnreachableError()

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return response, elapsed_ms


def assert_html(response: httpx.Response) -> None:
    """Raise NotHTMLError unless the response declares an HTML content type."""
    content_type = response.headers.get("content-type", "")
    if "text/html" not in content_type.lower():
        raise NotHTMLError()


def extract_word_count(soup: BeautifulSoup) -> int:
    """Approximate visible word count, ignoring script/style/noscript text."""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    words = re.findall(r"\b[\w'-]+\b", text)
    return len(words)


def analyze_html(html: str) -> dict:
    """Parse `html` and pull out the signals Page Pulse reports on."""
    soup = BeautifulSoup(html, "lxml")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag and title_tag.get_text(strip=True) else None

    meta_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    meta_description = None
    if meta_tag and meta_tag.get("content"):
        meta_description = meta_tag["content"].strip() or None

    h1_count = len(soup.find_all("h1"))

    images = soup.find_all("img")
    missing_alt_images = sum(
        1 for img in images if not img.get("alt") or not img["alt"].strip()
    )

    word_count = extract_word_count(soup)

    return {
        "title": title,
        "meta_description": meta_description,
        "h1_count": h1_count,
        "missing_alt_images": missing_alt_images,
        "word_count": word_count,
    }


async def run_audit(url: str) -> AuditResult:
    """End-to-end audit: fetch, validate content type, parse, return result."""
    response, elapsed_ms = await fetch_page(url)
    assert_html(response)

    extracted = analyze_html(response.text)

    return AuditResult(
        url=url,
        status=response.status_code,
        response_time_ms=elapsed_ms,
        title=extracted["title"],
        meta_description=extracted["meta_description"],
        h1_count=extracted["h1_count"],
        missing_alt_images=extracted["missing_alt_images"],
        word_count=extracted["word_count"],
    )
