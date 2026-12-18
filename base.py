"""Base abstraction and supported language registry for translation providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

from ..models import LanguageInfo

SUPPORTED_LANGUAGES: dict[str, LanguageInfo] = {
    "en": LanguageInfo(code="en", name="English", native_name="English", speech_locale="en-US"),
    "es": LanguageInfo(code="es", name="Spanish", native_name="Español", speech_locale="es-ES"),
    "fr": LanguageInfo(code="fr", name="French", native_name="Français", speech_locale="fr-FR"),
    "de": LanguageInfo(code="de", name="German", native_name="Deutsch", speech_locale="de-DE"),
    "hi": LanguageInfo(code="hi", name="Hindi", native_name="हिन्दी", speech_locale="hi-IN"),
    "te": LanguageInfo(code="te", name="Telugu", native_name="తెలుగు", speech_locale="te-IN"),
    "ja": LanguageInfo(code="ja", name="Japanese", native_name="日本語", speech_locale="ja-JP"),
    "zh": LanguageInfo(code="zh", name="Chinese (Simplified)", native_name="中文", speech_locale="zh-CN"),
    "ar": LanguageInfo(code="ar", name="Arabic", native_name="العربية", speech_locale="ar-SA"),
    "pt": LanguageInfo(code="pt", name="Portuguese", native_name="Português", speech_locale="pt-BR"),
    "it": LanguageInfo(code="it", name="Italian", native_name="Italiano", speech_locale="it-IT"),
    "ru": LanguageInfo(code="ru", name="Russian", native_name="Русский", speech_locale="ru-RU"),
}


@dataclass(frozen=True)
class ProviderResult:
    """Normalized translation response returned by any provider."""

    translated_text: str
    detected_source_lang: str
    provider_name: str
    provider_mode: Literal["live_api", "offline_fallback"]


class TranslationProvider(ABC):
    """Contract that every translation provider backend must implement."""

    name: str
    mode: Literal["live_api", "offline_fallback"] = "live_api"

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if this provider has the credentials/config needed to run."""

    @abstractmethod
    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        """Translate text from source_lang (or 'auto') to target_lang."""
