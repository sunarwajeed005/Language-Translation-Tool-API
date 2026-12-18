"""Unit tests for translation providers (Google, Azure, MyMemory, Offline)."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock
import requests

from src.config import Settings
from src.exceptions import ProviderAuthError, ProviderUnavailableError
from src.providers.azure_provider import AzureTranslatorProvider
from src.providers.google_provider import GoogleTranslateProvider
from src.providers.mymemory_provider import MyMemoryProvider
from src.providers.offline_provider import OfflineFallbackProvider, detect_language_heuristic


class TestOfflineFallbackProvider(unittest.TestCase):
    def setUp(self) -> None:
        self.provider = OfflineFallbackProvider()

    def test_exact_phrasebook_translation(self) -> None:
        res = self.provider.translate("Hello world", "en", "es")
        self.assertEqual(res.translated_text, "Hola mundo")
        self.assertEqual(res.detected_source_lang, "en")
        self.assertEqual(res.provider_mode, "offline_fallback")

    def test_reverse_phrasebook_auto_detect(self) -> None:
        res = self.provider.translate("Bonjour le monde", "auto", "en")
        self.assertEqual(res.translated_text, "Hello world")
        self.assertEqual(res.detected_source_lang, "fr")

    def test_word_glossary_substitution(self) -> None:
        res = self.provider.translate("Hello friend", "en", "es")
        self.assertEqual(res.translated_text, "Hola amigo")

    def test_same_language_passthrough(self) -> None:
        res = self.provider.translate("Testing passthrough", "en", "en")
        self.assertEqual(res.translated_text, "Testing passthrough")

    def test_script_detection(self) -> None:
        self.assertEqual(detect_language_heuristic("नमस्ते दुनिया"), "hi")
        self.assertEqual(detect_language_heuristic("నమస్కారం"), "te")
        self.assertEqual(detect_language_heuristic("こんにちは"), "ja")
        self.assertEqual(detect_language_heuristic("مرحبا"), "ar")


class TestCloudProvidersMocked(unittest.TestCase):
    def test_google_provider_success(self) -> None:
        mock_session = MagicMock()
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {
            "data": {
                "translations": [
                    {"translatedText": "Bonjour le monde", "detectedSourceLanguage": "en"}
                ]
            }
        }
        mock_session.post.return_value = mock_resp

        settings = Settings(google_translate_api_key="test-key")
        provider = GoogleTranslateProvider(settings, session=mock_session)
        res = provider.translate("Hello world", "auto", "fr")

        self.assertEqual(res.translated_text, "Bonjour le monde")
        self.assertEqual(res.detected_source_lang, "en")
        self.assertEqual(res.provider_name, "google")
        self.assertEqual(res.provider_mode, "live_api")

    def test_google_provider_missing_key_raises_auth_error(self) -> None:
        provider = GoogleTranslateProvider(Settings(google_translate_api_key=""))
        with self.assertRaises(ProviderAuthError):
            provider.translate("Hello", "en", "es")

    def test_google_provider_network_failure_raises_unavailable(self) -> None:
        mock_session = MagicMock()
        mock_session.post.side_effect = requests.ConnectionError("Network down")
        provider = GoogleTranslateProvider(
            Settings(google_translate_api_key="test-key"), session=mock_session
        )
        with self.assertRaises(ProviderUnavailableError):
            provider.translate("Hello", "en", "es")

    def test_azure_provider_success(self) -> None:
        mock_session = MagicMock()
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = [
            {
                "detectedLanguage": {"language": "en", "score": 1.0},
                "translations": [{"text": "Hallo Welt", "to": "de"}],
            }
        ]
        mock_session.post.return_value = mock_resp

        settings = Settings(azure_translator_key="azure-key", azure_translator_region="eastus")
        provider = AzureTranslatorProvider(settings, session=mock_session)
        res = provider.translate("Hello world", "auto", "de")

        self.assertEqual(res.translated_text, "Hallo Welt")
        self.assertEqual(res.detected_source_lang, "en")
        self.assertEqual(res.provider_name, "azure")

    def test_azure_provider_401_raises_auth_error(self) -> None:
        mock_session = MagicMock()
        mock_session.post.return_value = MagicMock(status_code=401)
        provider = AzureTranslatorProvider(
            Settings(azure_translator_key="bad-key"), session=mock_session
        )
        with self.assertRaises(ProviderAuthError):
            provider.translate("Hello", "en", "de")

    def test_mymemory_provider_success(self) -> None:
        mock_session = MagicMock()
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {
            "responseStatus": 200,
            "responseData": {"translatedText": "Ciao mondo"},
        }
        mock_session.get.return_value = mock_resp

        provider = MyMemoryProvider(Settings(), session=mock_session)
        res = provider.translate("Hello world", "en", "it")
        self.assertEqual(res.translated_text, "Ciao mondo")
        self.assertEqual(res.provider_name, "mymemory")


if __name__ == "__main__":
    unittest.main()
