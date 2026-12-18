"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the Language Translation Tool."""

    app_name: str = "CodeAlpha Language Translation Tool"
    app_version: str = "1.0.0"
    host: str = os.getenv("TASK1_HOST", "0.0.0.0")
    port: int = int(os.getenv("TASK1_PORT", "8001"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    # Provider selection: auto | google | azure | mymemory | offline
    translation_provider: str = os.getenv("TRANSLATION_PROVIDER", "auto").strip().lower()
    enable_offline_fallback: bool = (
        os.getenv("ENABLE_OFFLINE_FALLBACK", "true").strip().lower() in {"1", "true", "yes"}
    )

    # Google Cloud Translation API v2
    google_translate_api_key: str = os.getenv("GOOGLE_TRANSLATE_API_KEY", "").strip()
    google_translate_endpoint: str = os.getenv(
        "GOOGLE_TRANSLATE_ENDPOINT",
        "https://translation.googleapis.com/language/translate/v2",
    ).strip()

    # Microsoft Azure Translator API v3
    azure_translator_key: str = os.getenv("AZURE_TRANSLATOR_KEY", "").strip()
    azure_translator_region: str = os.getenv("AZURE_TRANSLATOR_REGION", "global").strip()
    azure_translator_endpoint: str = os.getenv(
        "AZURE_TRANSLATOR_ENDPOINT",
        "https://api.cognitive.microsofttranslator.com/translate",
    ).strip()

    # MyMemory Public Translation API
    mymemory_endpoint: str = os.getenv(
        "MYMEMORY_ENDPOINT",
        "https://api.mymemory.translated.net/get",
    ).strip()
    mymemory_email: str = os.getenv("MYMEMORY_EMAIL", "").strip()

    # Operational limits
    request_timeout_seconds: float = float(os.getenv("TRANSLATION_TIMEOUT_SECONDS", "8.0"))
    max_text_length: int = int(os.getenv("MAX_TRANSLATION_CHARS", "5000"))
    history_limit: int = int(os.getenv("TRANSLATION_HISTORY_LIMIT", "50"))


def get_settings() -> Settings:
    """Return a fresh Settings snapshot from current environment variables."""
    return Settings(
        host=os.getenv("TASK1_HOST", "0.0.0.0"),
        port=int(os.getenv("TASK1_PORT", "8001")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        translation_provider=os.getenv("TRANSLATION_PROVIDER", "auto").strip().lower(),
        enable_offline_fallback=os.getenv("ENABLE_OFFLINE_FALLBACK", "true").strip().lower()
        in {"1", "true", "yes"},
        google_translate_api_key=os.getenv("GOOGLE_TRANSLATE_API_KEY", "").strip(),
        google_translate_endpoint=os.getenv(
            "GOOGLE_TRANSLATE_ENDPOINT",
            "https://translation.googleapis.com/language/translate/v2",
        ).strip(),
        azure_translator_key=os.getenv("AZURE_TRANSLATOR_KEY", "").strip(),
        azure_translator_region=os.getenv("AZURE_TRANSLATOR_REGION", "global").strip(),
        azure_translator_endpoint=os.getenv(
            "AZURE_TRANSLATOR_ENDPOINT",
            "https://api.cognitive.microsofttranslator.com/translate",
        ).strip(),
        mymemory_endpoint=os.getenv(
            "MYMEMORY_ENDPOINT",
            "https://api.mymemory.translated.net/get",
        ).strip(),
        mymemory_email=os.getenv("MYMEMORY_EMAIL", "").strip(),
        request_timeout_seconds=float(os.getenv("TRANSLATION_TIMEOUT_SECONDS", "8.0")),
        max_text_length=int(os.getenv("MAX_TRANSLATION_CHARS", "5000")),
        history_limit=int(os.getenv("TRANSLATION_HISTORY_LIMIT", "50")),
    )
