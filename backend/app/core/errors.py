import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: object | None = None,
) -> JSONResponse:
    error: dict[str, object] = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    return JSONResponse(status_code=status_code, content={"error": error})


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, Mapping):
            message = str(detail.get("message", "Request failed."))
        else:
            message = str(detail)
        return _error_response(exc.status_code, "http_error", message)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {
                "location": list(error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return _error_response(
            422, "validation_error", "Request validation failed.", details
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(
        _request: Request, exc: IntegrityError
    ) -> JSONResponse:
        logger.info("Database constraint rejected a request.")
        return _error_response(
            409, "database_conflict", "The request conflicts with existing data."
        )

    @app.exception_handler(OperationalError)
    async def handle_operational_error(
        _request: Request, exc: OperationalError
    ) -> JSONResponse:
        logger.exception("Database connection or operation failed")
        return _error_response(
            503, "database_unavailable", "The database is currently unavailable."
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(
        _request: Request, exc: SQLAlchemyError
    ) -> JSONResponse:
        logger.exception("Database request failed")
        return _error_response(500, "database_error", "A database error occurred.")

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unexpected request failure")
        return _error_response(500, "internal_error", "An unexpected error occurred.")
