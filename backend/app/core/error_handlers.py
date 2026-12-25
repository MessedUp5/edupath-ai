import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.exceptions import AppError
from app.schemas.common import ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


async def app_error_handler(
    request: Request,
    exc: AppError,
) -> JSONResponse:
    response = ErrorResponse(
        code=exc.code,
        message=exc.message,
        details=exc.details,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json"),
    )


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    details = [
        ErrorDetail(
            field=".".join(str(part) for part in error["loc"]),
            message=error["msg"],
        )
        for error in exc.errors()
    ]

    response = ErrorResponse(
        code="VALIDATION_ERROR",
        message="Request validation failed.",
        details=details,
    )

    return JSONResponse(
        status_code=422,
        content=response.model_dump(mode="json"),
    )


async def http_error_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    response = ErrorResponse(
        code=f"HTTP_{exc.status_code}",
        message=(exc.detail if isinstance(exc.detail, str) else "HTTP request failed."),
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json"),
        headers=exc.headers,
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "Unhandled application exception",
        exc_info=exc,
    )

    response = ErrorResponse(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred.",
    )

    return JSONResponse(
        status_code=500,
        content=response.model_dump(mode="json"),
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )
    app.add_exception_handler(
        HTTPException,
        http_error_handler,
    )
    app.add_exception_handler(
        Exception,
        unexpected_error_handler,
    )
