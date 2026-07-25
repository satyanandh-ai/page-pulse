"""Page Pulse API — a lightweight website auditing service.

Run locally with:
    uvicorn app:app --reload
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from analyzer import InvalidURLError, PagePulseError, run_audit
from models import AnalyzeRequest, AnalyzeResponse, ErrorResponse
from utils import is_valid_url, normalize_url

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("page_pulse")

app = FastAPI(
    title="Page Pulse API",
    description="Audits a URL for basic on-page SEO and performance signals.",
    version="1.0.0",
)

# Allow the Vercel-hosted frontend (and local dev) to call this API.
# Tighten `allow_origins` to your deployed frontend URL before shipping.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(PagePulseError)
async def page_pulse_error_handler(request: Request, exc: PagePulseError) -> JSONResponse:
    """Map every domain-specific failure to the JSON error contract."""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(error=exc.message).model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Never leak stack traces; log server-side and return a generic 500."""
    logger.exception("Unhandled error while processing %s", request.url)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="Internal server error").model_dump(),
    )

@app.get("/")
async def root() -> dict:
    """Simple liveness/info endpoint, handy for Render health checks."""
    return {
        "service": "Page Pulse API",
        "status": "ok",
        "docs": "/docs",
    }


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post(
    "/analyze",
    response_model=AnalyzeResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid URL"},
        415: {"model": ErrorResponse, "description": "Content is not HTML"},
        502: {"model": ErrorResponse, "description": "Unable to connect"},
        504: {"model": ErrorResponse, "description": "Request timed out"},
    },
)
async def analyze(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Fetch `payload.url`, audit it, and return structured page signals."""
    url = normalize_url(payload.url)

    if not is_valid_url(url):
        raise InvalidURLError()

    result = await run_audit(url)

    return AnalyzeResponse(
        url=result.url,
        status=result.status,
        response_time_ms=result.response_time_ms,
        title=result.title,
        meta_description=result.meta_description,
        h1_count=result.h1_count,
        missing_alt_images=result.missing_alt_images,
        word_count=result.word_count,
    )
