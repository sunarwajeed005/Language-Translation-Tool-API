"""API integration tests for Task 1 FastAPI application."""

from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from src.app import create_app
from src.config import Settings


class TestTranslationAPI(unittest.TestCase):
    def setUp(self) -> None:
        settings = Settings(translation_provider="offline", enable_offline_fallback=True)
        self.client = TestClient(create_app(settings=settings))

    def test_ui_serves_html(self) -> None:
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Language Translation Tool", res.text)

    def test_health_endpoint(self) -> None:
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["default_provider"], "offline")

    def test_languages_endpoint(self) -> None:
        res = self.client.get("/api/languages")
        self.assertEqual(res.status_code, 200)
        codes = {lang["code"] for lang in res.json()["languages"]}
        self.assertTrue({"en", "es", "fr", "de", "hi", "te"}.issubset(codes))

    def test_translate_and_history_workflow(self) -> None:
        res = self.client.post(
            "/api/translate",
            json={
                "text": "Good morning",
                "source_lang": "en",
                "target_lang": "hi",
                "provider": "offline",
            },
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["translated_text"], "सुप्रभात")
        self.assertEqual(body["provider_mode"], "offline_fallback")

        hist = self.client.get("/api/history")
        self.assertEqual(hist.status_code, 200)
        self.assertEqual(hist.json()["total"], 1)

        clear = self.client.delete("/api/history")
        self.assertEqual(clear.status_code, 200)
        self.assertEqual(clear.json()["cleared"], 1)

    def test_blank_text_returns_422(self) -> None:
        res = self.client.post(
            "/api/translate",
            json={"text": "   ", "source_lang": "en", "target_lang": "es"},
        )
        self.assertEqual(res.status_code, 422)
        self.assertEqual(res.json()["error_code"], "VALIDATION_ERROR")

    def test_unsupported_language_returns_400(self) -> None:
        res = self.client.post(
            "/api/translate",
            json={"text": "Hello", "source_lang": "en", "target_lang": "invalid"},
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["error_code"], "UNSUPPORTED_LANGUAGE")

    def test_unconfigured_explicit_google_provider_returns_502(self) -> None:
        res = self.client.post(
            "/api/translate",
            json={
                "text": "Hello",
                "source_lang": "en",
                "target_lang": "es",
                "provider": "google",
            },
        )
        self.assertEqual(res.status_code, 502)
        self.assertEqual(res.json()["error_code"], "PROVIDER_AUTH_ERROR")


if __name__ == "__main__":
    unittest.main()
