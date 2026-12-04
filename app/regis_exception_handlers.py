"""Registro global de manejadores de excepciones para FastAPI."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from serum.core.exceptions import (
    AppException,
    BusinessRuleException,
    DuplicateException,
    NotFoundException,
    UnauthorizedException,
)

_HTTP_STATUS_CODES: dict[int, str] = {
    status.HTTP_401_UNAUTHORIZED: "UNAUTHORIZED",
    status.HTTP_403_FORBIDDEN: "FORBIDDEN",
}


def _app_exception_response(
    exc: AppException,
    status_code: int,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "detail": str(exc),
            "code": exc.code,
            "reason": exc.reason,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registra los handlers de excepciones de dominio y HTTPException."""

    @app.exception_handler(NotFoundException)
    async def not_found_handler(
        request: Request, exc: NotFoundException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_404_NOT_FOUND)

    @app.exception_handler(DuplicateException)
    async def duplicate_handler(
        request: Request, exc: DuplicateException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_409_CONFLICT)

    @app.exception_handler(UnauthorizedException)
    async def unauthorized_handler(
        request: Request, exc: UnauthorizedException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_401_UNAUTHORIZED)

    @app.exception_handler(BusinessRuleException)
    async def business_rule_handler(
        request: Request, exc: BusinessRuleException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(AppException)
    async def app_exception_handler(
        request: Request, exc: AppException
    ) -> JSONResponse:
        return _app_exception_response(exc, status.HTTP_400_BAD_REQUEST)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        code = _HTTP_STATUS_CODES.get(exc.status_code, "HTTP_ERROR")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "detail": exc.detail,
                "code": code,
                "reason": exc.detail if isinstance(exc.detail, str) else None,
            },
            headers=exc.headers,
        )
