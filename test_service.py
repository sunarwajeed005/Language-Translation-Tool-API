"""Unit tests for TranslationService routing, validation, and history."""

from __future__ import annotations

import unittest

from src.config import Settings
from src.exceptions import (
    InvalidTranslationInputError,
    ProviderUnavailableError,
    UnsupportedLanguageError,
)
from src.models import TranslateRequest
from src.providers.base import ProviderResult, TranslationProvider
from src.providers.offline_provider import OfflineFallbackProvider
from src.service import TranslationService


class FailingLiveProvider(TranslationProvider):
    name = "mymemory"
    mode = "live_api"

    def is_configured(self) -> bool:
        return True

    def translate(self, text: str, source_lang: str, target_lang: str) -> ProviderResult:
        raise ProviderUnavailableError(self.name, "Simulated upstream timeout")


class TestTranslationService(unittest.TestCase):
    def test_auto_mode_falls_back_transparently_when_live_provider_fails(self) -> None:
        settings = Settings(translation_provider="auto", enable_offline_fallback=True)
        service = TranslationService(
            settings,
            providers={
                "mymemory": FailingLiveProvider(),
                "offline": OfflineFallbackProvider(),
            },
        )
        req = TranslateRequest(text="Hello world", source_lang="en", target_lang="es")
        res = service.translate(req)

        self.assertEqual(res.translated_text, "Hola mundo")
        self.assertEqual(res.provider_used, "offline_fallback")
        self.assertEqual(res.provider_mode, "offline_fallback")
        self.assertIn("Simulated upstream timeout", res.fallback_reason or "")
        self.assertEqual(len(service.get_history()), 1)

    def test_auto_mode_raises_when_fallback_disabled(self) -> None:
        settings = Settings(translation_provider="auto", enable_offline_fallback=False)
        service = TranslationService(
            settings,
            providers={"mymemory": FailingLiveProvider()},
        )
        req = TranslateRequest(text="Hello world", source_lang="en", target_lang="es")
        with self.assertRaises(ProviderUnavailableError):
            service.translate(req)

    def test_unsupported_language_raises(self) -> None:
        service = TranslationService(Settings(translation_provider="offline"))
        with self.assertRaises(UnsupportedLanguageError):
            service.translate(TranslateRequest(text="Hello", source_lang="xx", target_lang="es"))
        with self.assertRaises(UnsupportedLanguageError):
            service.translate(TranslateRequest(text="Hello", source_lang="en", target_lang="zz"))

    def test_max_length_validation(self) -> None:
        service = TranslationService(Settings(translation_provider="offline", max_text_length=10))
        with self.assertRaises(InvalidTranslationInputError):
            service.translate(TranslateRequest(text="This text is too long", source_lang="en", target_lang="es"))

    def test_history_clear(self) -> None:
        service = TranslationService(Settings(translation_provider="offline"))
        service.translate(TranslateRequest(text="Thank you", source_lang="en", target_lang="fr"))
        self.assertEqual(len(service.get_history()), 1)
        removed = service.clear_history()
        self.assertEqual(removed, 1)
        self.assertEqual(len(service.get_history()), 0)


if __name__ == "__main__":
    unittest.main()
