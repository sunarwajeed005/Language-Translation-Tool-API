"""Custom exception hierarchy for centralized error handling."""

from __future__ import annotations


class TranslationError(Exception):
    """Base exception for translation domain errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "TRANSLATION_ERROR",
        status_code: int = 500,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}


class UnsupportedLanguageError(TranslationError):
    """Raised when a requested source or target language code is unsupported."""

    def __init__(self, language_code: str, field: str = "language") -> None:
        super().__init__(
            f"Unsupported {field} code: '{language_code}'.",
            error_code="UNSUPPORTED_LANGUAGE",
            status_code=400,
            details={"field": field, "language_code": language_code},
        )


class InvalidTranslationInputError(TranslationError):
    """Raised when input text fails domain validation rules."""

    def __init__(self, message: str, details: dict | None = None) -> None:
        super().__init__(
            message,
            error_code="INVALID_INPUT",
            status_code=400,
            details=details or {},
        )


class ProviderAuthError(TranslationError):
    """Raised when external provider credentials are missing or rejected."""

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(
            message,
            error_code="PROVIDER_AUTH_ERROR",
            status_code=502,
            details={"provider": provider},
        )


class ProviderUnavailableError(TranslationError):
    """Raised when a translation provider cannot be reached or returns an error."""

    def __init__(self, provider: str, message: str) -> None:
        super().__init__(
            message,
            error_code="PROVIDER_UNAVAILABLE",
            status_code=503,
            details={"provider": provider},
        )
