"""Core translation orchestration service with provider resolution and history."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import logging
import threading
import time

from .config import Settings
from .exceptions import (
    InvalidTranslationInputError,
    ProviderAuthError,
    ProviderUnavailableError,
    UnsupportedLanguageError,
)
from .models import LanguageInfo, TranslateRequest, TranslateResponse
from .providers import (
    SUPPORTED_LANGUAGES,
    AzureTranslatorProvider,
    GoogleTranslateProvider,
    MyMemoryProvider,
    OfflineFallbackProvider,
    ProviderResult,
    TranslationProvider,
)

logger = logging.getLogger("task1.translator.service")


class TranslationService:
    """Validates translation requests, routes to providers, and tracks history."""

    def __init__(
        self,
        settings: Settings,
        providers: dict[str, TranslationProvider] | None = None,
    ) -> None:
        self._settings = settings
        self._providers: dict[str, TranslationProvider] = providers or {
            "google": GoogleTranslateProvider(settings),
            "azure": AzureTranslatorProvider(settings),
            "mymemory": MyMemoryProvider(settings),
            "offline": OfflineFallbackProvider(),
        }
        self._history: deque[TranslateResponse] = deque(maxlen=settings.history_limit)
        self._lock = threading.Lock()

    def list_languages(self) -> list[LanguageInfo]:
        """Return all supported languages ordered alphabetically by name."""
        return sorted(SUPPORTED_LANGUAGES.values(), key=lambda lang: lang.name)

    def configured_live_providers(self) -> list[str]:
        """Return names of live API providers that are currently configured."""
        return [
            name
            for name, provider in self._providers.items()
            if provider.mode == "live_api" and provider.is_configured()
        ]

    def get_history(self) -> list[TranslateResponse]:
        """Return recent translations newest-first."""
        with self._lock:
            return list(self._history)

    def clear_history(self) -> int:
        """Clear translation history and return number of removed entries."""
        with self._lock:
            count = len(self._history)
            self._history.clear()
            return count

    def translate(self, request: TranslateRequest) -> TranslateResponse:
        """Validate input, select provider, execute translation, and record history."""
        if len(request.text) > self._settings.max_text_length:
            raise InvalidTranslationInputError(
                f"Text exceeds maximum length of {self._settings.max_text_length} characters.",
                details={"max_length": self._settings.max_text_length, "actual": len(request.text)},
            )

        if request.source_lang != "auto" and request.source_lang not in SUPPORTED_LANGUAGES:
            raise UnsupportedLanguageError(request.source_lang, field="source_lang")

        if request.target_lang not in SUPPORTED_LANGUAGES:
            raise UnsupportedLanguageError(request.target_lang, field="target_lang")

        requested_provider = (request.provider or self._settings.translation_provider).lower()
        start = time.perf_counter()
        result, fallback_reason = self._execute_with_routing(
            text=request.text,
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            requested_provider=requested_provider,
        )
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        response = TranslateResponse(
            original_text=request.text,
            translated_text=result.translated_text,
            source_lang=request.source_lang,
            detected_source_lang=result.detected_source_lang,
            target_lang=request.target_lang,
            provider_used=result.provider_name,
            provider_mode=result.provider_mode,
            fallback_reason=fallback_reason,
            character_count=len(request.text),
            latency_ms=latency_ms,
            timestamp=datetime.now(timezone.utc),
        )

        with self._lock:
            self._history.appendleft(response)

        logger.info(
            "Translated %d chars (%s -> %s) via %s [%s] in %.2f ms",
            response.character_count,
            response.detected_source_lang,
            response.target_lang,
            response.provider_used,
            response.provider_mode,
            response.latency_ms,
        )
        return response

    def _execute_with_routing(
        self,
        *,
        text: str,
        source_lang: str,
        target_lang: str,
        requested_provider: str,
    ) -> tuple[ProviderResult, str | None]:
        """Resolve provider chain and execute translation with transparent fallback."""
        if requested_provider == "offline":
            return self._providers["offline"].translate(text, source_lang, target_lang), None

        if requested_provider in {"google", "azure", "mymemory"}:
            provider = self._providers[requested_provider]
            return provider.translate(text, source_lang, target_lang), None

        # Auto mode: prefer configured paid cloud APIs, then MyMemory, then offline fallback.
        candidate_order: list[str] = []
        for name in ("google", "azure", "mymemory"):
            provider = self._providers.get(name)
            if provider and provider.is_configured():
                candidate_order.append(name)

        last_error: str | None = None
        for name in candidate_order:
            try:
                result = self._providers[name].translate(text, source_lang, target_lang)
                return result, None
            except (ProviderAuthError, ProviderUnavailableError) as exc:
                last_error = f"{name}: {exc.message}"
                logger.warning("Provider '%s' failed (%s); trying next provider.", name, exc.message)

        if self._settings.enable_offline_fallback and "offline" in self._providers:
            reason = last_error or "No live translation API configured."
            result = self._providers["offline"].translate(text, source_lang, target_lang)
            return result, reason

        raise ProviderUnavailableError(
            "auto",
            last_error or "No translation provider is currently available.",
        )
