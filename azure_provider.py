"""Microsoft Azure AI Translator API v3 provider."""

from __future__ import annotations

import logging
import uuid
import requests

from ..config import Settings
from ..exceptions import ProviderAuthError, ProviderUnavailableError
from .base import ProviderResult, TranslationProvider

logger = logging.getLogger("task1.translator.azure")


class AzureTranslatorProvider(TranslationProvider):
    """Adapter for Microsoft Azure Translator REST API v3.0."""

    name = "azure"
    mode = "live_api"

    def __init__(self, settings: Settings, session: requests.Session | None = None) -> None:
        self._settings = settings
        self._session = session or requests.Session()

    def is_configured(self) -> bool:
        return bool(self._settings.azure_translator_key)

    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        if not self.is_configured():
            raise ProviderAuthError(
                self.name,
                "AZURE_TRANSLATOR_KEY is not configured.",
            )

        params: dict[str, str] = {"api-version": "3.0", "to": target_lang}
        if source_lang != "auto":
            params["from"] = source_lang

        headers = {
            "Ocp-Apim-Subscription-Key": self._settings.azure_translator_key,
            "Ocp-Apim-Subscription-Region": self._settings.azure_translator_region,
            "Content-Type": "application/json",
            "X-ClientTraceId": str(uuid.uuid4()),
        }

        try:
            response = self._session.post(
                self._settings.azure_translator_endpoint,
                params=params,
                headers=headers,
                json=[{"text": text}],
                timeout=self._settings.request_timeout_seconds,
            )
        except requests.RequestException as exc:
            logger.warning("Azure Translator network error: %s", exc)
            raise ProviderUnavailableError(
                self.name,
                f"Failed to reach Microsoft Azure Translator API: {exc}",
            ) from exc

        if response.status_code in {401, 403}:
            raise ProviderAuthError(
                self.name,
                "Microsoft Azure Translator API rejected the configured subscription key.",
            )
        if response.status_code >= 400:
            raise ProviderUnavailableError(
                self.name,
                f"Microsoft Azure Translator API returned HTTP {response.status_code}.",
            )

        try:
            body = response.json()
            entry = body[0]
            translated = entry["translations"][0]["text"]
            detected = entry.get("detectedLanguage", {}).get("language", source_lang)
            if detected == "auto":
                detected = "en"
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailableError(
                self.name,
                "Unexpected response format from Microsoft Azure Translator API.",
            ) from exc

        return ProviderResult(
            translated_text=translated,
            detected_source_lang=detected.lower(),
            provider_name=self.name,
            provider_mode=self.mode,
        )
