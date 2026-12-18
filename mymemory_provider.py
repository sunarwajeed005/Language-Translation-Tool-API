"""MyMemory public REST Translation API provider (no API key required)."""

from __future__ import annotations

import logging
import requests

from ..config import Settings
from ..exceptions import ProviderUnavailableError
from .base import ProviderResult, TranslationProvider
from .offline_provider import detect_language_heuristic

logger = logging.getLogger("task1.translator.mymemory")


class MyMemoryProvider(TranslationProvider):
    """Adapter for the free MyMemory Translation REST API."""

    name = "mymemory"
    mode = "live_api"

    def __init__(self, settings: Settings, session: requests.Session | None = None) -> None:
        self._settings = settings
        self._session = session or requests.Session()

    def is_configured(self) -> bool:
        return bool(self._settings.mymemory_endpoint)

    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        effective_source = (
            detect_language_heuristic(text) if source_lang == "auto" else source_lang
        )
        if effective_source == target_lang:
            return ProviderResult(
                translated_text=text,
                detected_source_lang=effective_source,
                provider_name=self.name,
                provider_mode=self.mode,
            )

        params: dict[str, str] = {
            "q": text,
            "langpair": f"{effective_source}|{target_lang}",
        }
        if self._settings.mymemory_email:
            params["de"] = self._settings.mymemory_email

        try:
            response = self._session.get(
                self._settings.mymemory_endpoint,
                params=params,
                timeout=self._settings.request_timeout_seconds,
            )
        except requests.RequestException as exc:
            logger.warning("MyMemory network error: %s", exc)
            raise ProviderUnavailableError(
                self.name,
                f"Failed to reach MyMemory API: {exc}",
            ) from exc

        if response.status_code >= 400:
            raise ProviderUnavailableError(
                self.name,
                f"MyMemory API returned HTTP {response.status_code}.",
            )

        try:
            body = response.json()
            status_code = int(body.get("responseStatus", 200))
            if status_code >= 400:
                raise ProviderUnavailableError(
                    self.name,
                    str(body.get("responseDetails", "MyMemory translation error.")),
                )
            translated = body["responseData"]["translatedText"]
        except ProviderUnavailableError:
            raise
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderUnavailableError(
                self.name,
                "Unexpected response format from MyMemory API.",
            ) from exc

        return ProviderResult(
            translated_text=translated,
            detected_source_lang=effective_source,
            provider_name=self.name,
            provider_mode=self.mode,
        )
