# Task 1 — Language Translation Tool

A full-stack Language Translation Tool built with **FastAPI** and a responsive **HTML/CSS/JS** web interface. It supports **Google Cloud Translation API v2**, **Microsoft Azure Translator API v3**, **MyMemory Public REST API**, and a transparent **Offline Fallback Provider** for air-gapped or credential-free evaluation.

## Features
- **Multi-Provider Backend**: Plug-and-play provider architecture supporting Google Cloud Translate, Microsoft Azure Translator, MyMemory (keyless REST API), and a clearly labeled Offline Fallback provider.
- **12 Supported Languages**: English, Spanish, French, German, Hindi, Telugu, Japanese, Chinese (Simplified), Arabic, Portuguese, Italian, and Russian, plus automatic source language detection.
- **Interactive Web UI**: Language swap, character counter (5,000-char limit), sample phrases, loading/error/empty/success states, translation history, **Copy to Clipboard**, and **Text-to-Speech (Web Speech API)**.
- **OpenAPI / Swagger Docs**: Interactive API documentation at `/docs`.

## Run Independently

```bash
cd task-1
pip install -r requirements.txt
uvicorn src.app:app --host 0.0.0.0 --port 8001 --reload
```

Open `http://localhost:8001` in your browser (or `http://localhost:8001/docs` for Swagger UI).

## API Endpoints
- `GET /api/health` — Service health and configured live providers.
- `GET /api/languages` — Supported languages and BCP-47 speech locales.
- `POST /api/translate` — Translate text (`text`, `source_lang`, `target_lang`, optional `provider`).
- `GET /api/history` — Retrieve recent translations.
- `DELETE /api/history` — Clear translation history.

### Example `curl` Request
```bash
curl -X POST http://localhost:8001/api/translate \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello world", "source_lang": "en", "target_lang": "es", "provider": "auto"}'
```

## Run Tests

```bash
cd task-1
python3 -m unittest discover -s tests -v
```
