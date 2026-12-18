"""Google Cloud Translation API v2 provider."""

from __future__ import annotations

import html
import logging
import requests

from ..config import Settings
from ..exceptions import ProviderAuthError, ProviderUnavailableError
from .base import ProviderResult, TranslationProvider

logger = logging.getLogger("task1.translator.google")


class GoogleTranslateProvider(TranslationProvider):
    """Adapter for Google Cloud Translation API v2."""

    name = "google"
    mode = "live_api"

    def __init__(self, settings: Settings, session: requests.Session | None = None) -> None:
        self._settings = settings
        self._session = session or requests.Session()

    def is_configured(self) -> bool:
        return bool(self._settings.google_translate_api_key)

    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        if not self.is_configured():
            raise ProviderAuthError(
                self.name,
                "GOOGLE_TRANSLATE_API_KEY is not configured.",
            )

        payload: dict[str, str] = {
            "q": text,
            "target": target_lang,
            "format": "text",
        }
        if source_lang != "auto":
            payload["source"] = source_lang

        try:
            response = self._session.post(
                self._settings.google_translate_endpoint,
                params={"key": self._settings.google_translate_api_key},
                json=payload,
                timeout=self._settings.request_timeout_seconds,
            )
        except requests.RequestException as exc:
            logger.warning("Google Translate network error: %s", exc)
            raise ProviderUnavailableError(
                self.name,
                f"Failed to reach Google Translate API: {exc}",
            ) from exc

        if response.status_code in {401, 403}:
            raise ProviderAuthError(
                self.name,
                "Google Translate API rejected the configured API key.",
            )
        if response.status_code >= 400:
            raise ProviderUnavailableError(
                self.name,
                f"Google Translate API returned HTTP {response.status_code}.",
            )

        try:
            body = response.json()
            translations = body["data"]["translations"]
            first = translations[0]
            translated = html.unescape(first["translatedText"])
            detected = first.get("detectedSourceLanguage", source_lang)
            if detected == "auto":
                detected = "en"
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailableError(
                self.name,
                "Unexpected response format from Google Translate API.",
            ) from exc

        return ProviderResult(
            translated_text=translated,
            detected_source_lang=detected.lower(),
            provider_name=self.name,
            provider_mode=self.mode,
        )
