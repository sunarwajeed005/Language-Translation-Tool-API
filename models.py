"""Pydantic request and response schemas for the Language Translation API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class LanguageInfo(BaseModel):
    """Metadata describing a supported language."""

    code: str = Field(..., description="ISO 639-1 language code (e.g., 'en', 'es', 'hi').")
    name: str = Field(..., description="English display name.")
    native_name: str = Field(..., description="Native language name.")
    speech_locale: str = Field(..., description="BCP-47 locale for Web Speech TTS.")


class TranslateRequest(BaseModel):
    """Payload for requesting a text translation."""

    text: str = Field(..., min_length=1, max_length=5000, description="Text to translate.")
    source_lang: str = Field(
        default="auto",
        description="Source ISO 639-1 language code or 'auto' for automatic detection.",
    )
    target_lang: str = Field(
        ...,
        description="Target ISO 639-1 language code (e.g., 'es', 'fr', 'de', 'hi').",
    )
    provider: Literal["auto", "google", "azure", "mymemory", "offline"] | None = Field(
        default=None,
        description="Optional provider override. Defaults to server configuration.",
    )

    @field_validator("text")
    @classmethod
    def validate_non_blank_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Input text must not be empty or whitespace only.")
        return cleaned

    @field_validator("source_lang", "target_lang")
    @classmethod
    def normalize_lang_code(cls, value: str) -> str:
        return value.strip().lower()


class TranslateResponse(BaseModel):
    """Structured translation result returned by the API."""

    original_text: str
    translated_text: str
    source_lang: str
    detected_source_lang: str
    target_lang: str
    provider_used: str = Field(..., description="Provider identifier that fulfilled the request.")
    provider_mode: Literal["live_api", "offline_fallback"] = Field(
        ...,
        description="Explicitly distinguishes live external API responses from offline fallback.",
    )
    fallback_reason: str | None = Field(
        default=None,
        description="Populated when an automatic fallback occurred.",
    )
    character_count: int
    latency_ms: float
    timestamp: datetime


class LanguagesResponse(BaseModel):
    """List of supported languages and active provider status."""

    languages: list[LanguageInfo]
    default_provider: str
    configured_live_providers: list[str]


class HistoryResponse(BaseModel):
    """Recent translation history."""

    items: list[TranslateResponse]
    total: int


class HealthResponse(BaseModel):
    """Service health status."""

    status: Literal["ok"]
    service: str
    version: str
    default_provider: str
    configured_live_providers: list[str]
    offline_fallback_enabled: bool


class ErrorResponse(BaseModel):
    """Consistent error envelope for all API error responses."""

    error_code: str
    message: str
    details: dict = Field(default_factory=dict)
