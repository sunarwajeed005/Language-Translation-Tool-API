"""FastAPI application entry point for Task 1: Language Translation Tool."""

from __future__ import annotations

from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings, get_settings
from .exceptions import TranslationError
from .logging_config import configure_logging
from .models import (
    ErrorResponse,
    HealthResponse,
    HistoryResponse,
    LanguagesResponse,
    TranslateRequest,
    TranslateResponse,
)
from .service import TranslationService

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app(
    settings: Settings | None = None,
    service: TranslationService | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    active_settings = settings or get_settings()
    logger = configure_logging(active_settings.log_level)
    translation_service = service or TranslationService(active_settings)

    app = FastAPI(
        title=active_settings.app_name,
        version=active_settings.app_version,
        description=(
            "Full-stack Language Translation Tool supporting Google Cloud Translate, "
            "Microsoft Azure Translator, MyMemory REST API, and a transparent offline fallback."
        ),
    )

    app.state.settings = active_settings
    app.state.service = translation_service

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.exception_handler(TranslationError)
    async def handle_translation_error(_request: Request, exc: TranslationError) -> JSONResponse:
        logger.warning("Domain error [%s]: %s", exc.error_code, exc.message)
        payload = ErrorResponse(
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        )
        return JSONResponse(status_code=exc.status_code, content=jsonable_encoder(payload))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        sanitized_errors = [
            {
                "loc": list(err.get("loc", [])),
                "msg": str(err.get("msg", "Invalid value")),
                "type": str(err.get("type", "validation_error")),
            }
            for err in exc.errors()
        ]
        payload = ErrorResponse(
            error_code="VALIDATION_ERROR",
            message="Request payload failed validation.",
            details={"errors": sanitized_errors},
        )
        return JSONResponse(status_code=422, content=jsonable_encoder(payload))

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        payload = ErrorResponse(
            error_code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
            details={},
        )
        return JSONResponse(status_code=500, content=jsonable_encoder(payload))

    @app.get("/", include_in_schema=False)
    async def serve_ui() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/health", response_model=HealthResponse, tags=["System"])
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=active_settings.app_name,
            version=active_settings.app_version,
            default_provider=active_settings.translation_provider,
            configured_live_providers=translation_service.configured_live_providers(),
            offline_fallback_enabled=active_settings.enable_offline_fallback,
        )

    @app.get("/api/languages", response_model=LanguagesResponse, tags=["Translation"])
    async def list_languages() -> LanguagesResponse:
        return LanguagesResponse(
            languages=translation_service.list_languages(),
            default_provider=active_settings.translation_provider,
            configured_live_providers=translation_service.configured_live_providers(),
        )

    @app.post(
        "/api/translate",
        response_model=TranslateResponse,
        responses={400: {"model": ErrorResponse}, 502: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
        tags=["Translation"],
    )
    async def translate_text(payload: TranslateRequest) -> TranslateResponse:
        return translation_service.translate(payload)

    @app.get("/api/history", response_model=HistoryResponse, tags=["Translation"])
    async def get_history() -> HistoryResponse:
        items = translation_service.get_history()
        return HistoryResponse(items=items, total=len(items))

    @app.delete("/api/history", tags=["Translation"])
    async def clear_history() -> dict[str, int]:
        removed = translation_service.clear_history()
        return {"cleared": removed}

    return app


app = create_app()
