"""
MODULE 16: ERROR HANDLING (part 1 - exception types + handlers)

Defines platform-specific exceptions and registers FastAPI exception
handlers so every error returns a consistent JSON envelope and is logged
through Loguru, instead of leaking raw tracebacks to API consumers.
"""
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging_config import logger


class IndcadError(Exception):
    """Base class for all application-raised errors."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    def __init__(self, message: str, *, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(IndcadError):
    status_code = status.HTTP_404_NOT_FOUND


class ExternalServiceError(IndcadError):
    """Raised when an upstream dependency (OpenAI, WordPress, Google) fails."""

    status_code = status.HTTP_502_BAD_GATEWAY


class ConfigurationError(IndcadError):
    """Raised when a required setting/credential is missing."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(IndcadError)
    async def _indcad_error_handler(request: Request, exc: IndcadError) -> JSONResponse:
        logger.error(f"[API] {request.method} {request.url.path} -> {exc.__class__.__name__}: {exc.message}")
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.__class__.__name__, "detail": exc.message},
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        logger.warning(f"[API] {request.method} {request.url.path} -> validation error: {exc.errors()}")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"error": "ValidationError", "detail": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(f"[API] {request.method} {request.url.path} -> unhandled exception: {exc}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "InternalServerError", "detail": "An unexpected error occurred."},
        )
