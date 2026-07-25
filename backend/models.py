"""Pydantic models for Page Pulse API requests and responses."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    """Incoming payload for POST /analyze."""

    url: str = Field(..., description="The URL to audit, e.g. https://example.com")

    @field_validator("url")
    @classmethod
    def strip_whitespace(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("URL must not be empty")
        return value


class AnalyzeResponse(BaseModel):
    """Successful audit result returned by POST /analyze."""

    url: str
    status: int
    response_time_ms: int
    title: Optional[str] = None
    meta_description: Optional[str] = None
    h1_count: int
    missing_alt_images: int
    word_count: int
    analyzed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    class Config:
        json_encoders = {datetime: lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")}


class ErrorResponse(BaseModel):
    """Uniform error envelope for every failure mode."""

    error: str
