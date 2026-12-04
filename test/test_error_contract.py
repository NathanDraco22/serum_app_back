"""Pruebas para el contrato de errores de dominio y HTTPException."""

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from regis_exception_handlers import register_exception_handlers
from serum.core.exceptions import (
    AppException,
    BusinessRuleException,
    CashShiftNotOpen,
    DuplicateException,
    NotFoundException,
    OrderAlreadyPaid,
    OrderNotFound,
    UnauthorizedException,
)


def _create_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    async def raise_not_found() -> None:
        raise NotFoundException("CUSTOM_NOT_FOUND", "No existe el recurso.")

    @app.get("/duplicate")
    async def raise_duplicate() -> None:
        raise DuplicateException("DUPLICATE_CODE", "El código ya está en uso.")

    @app.get("/unauthorized")
    async def raise_unauthorized() -> None:
        raise UnauthorizedException()

    @app.get("/business-rule")
    async def raise_business_rule() -> None:
        raise BusinessRuleException("SHIFT_LOCKED", "El turno está cerrado.")

    @app.get("/app-error")
    async def raise_app_error() -> None:
        raise AppException("GENERIC_DOMAIN", "Fallo de dominio.")

    @app.get("/typed-shift")
    async def raise_typed_shift() -> None:
        raise CashShiftNotOpen()

    @app.get("/typed-order-paid")
    async def raise_typed_order_paid() -> None:
        raise OrderAlreadyPaid("La orden ya fue pagada.")

    @app.get("/typed-order-not-found")
    async def raise_typed_order_not_found() -> None:
        raise OrderNotFound()

    @app.get("/http-401")
    async def raise_http_401() -> None:
        raise HTTPException(
            status_code=401,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.get("/http-403")
    async def raise_http_403() -> None:
        raise HTTPException(status_code=403, detail="Permisos insuficientes")

    @app.get("/http-418")
    async def raise_http_418() -> None:
        raise HTTPException(status_code=418, detail={"raw": "object"})

    return app


def test_domain_exceptions_return_contract_payload() -> None:
    client = TestClient(_create_test_app())

    r404 = client.get("/not-found")
    assert r404.status_code == 404
    assert r404.json() == {
        "detail": "CUSTOM_NOT_FOUND: No existe el recurso.",
        "code": "CUSTOM_NOT_FOUND",
        "reason": "No existe el recurso.",
    }

    r409 = client.get("/duplicate")
    assert r409.status_code == 409
    assert r409.json() == {
        "detail": "DUPLICATE_CODE: El código ya está en uso.",
        "code": "DUPLICATE_CODE",
        "reason": "El código ya está en uso.",
    }

    r401 = client.get("/unauthorized")
    assert r401.status_code == 401
    assert r401.json() == {
        "detail": "UNAUTHORIZED",
        "code": "UNAUTHORIZED",
        "reason": None,
    }

    r400 = client.get("/business-rule")
    assert r400.status_code == 400
    assert r400.json() == {
        "detail": "SHIFT_LOCKED: El turno está cerrado.",
        "code": "SHIFT_LOCKED",
        "reason": "El turno está cerrado.",
    }

    r_app = client.get("/app-error")
    assert r_app.status_code == 400
    assert r_app.json() == {
        "detail": "GENERIC_DOMAIN: Fallo de dominio.",
        "code": "GENERIC_DOMAIN",
        "reason": "Fallo de dominio.",
    }


def test_typed_legacy_exceptions_preserve_codes_and_statuses() -> None:
    client = TestClient(_create_test_app())

    r_shift = client.get("/typed-shift")
    assert r_shift.status_code == 400
    assert r_shift.json() == {
        "detail": "CASH_SHIFT_NOT_OPEN",
        "code": "CASH_SHIFT_NOT_OPEN",
        "reason": None,
    }

    r_paid = client.get("/typed-order-paid")
    assert r_paid.status_code == 400
    assert r_paid.json() == {
        "detail": "ORDER_NOT_PAYABLE: La orden ya fue pagada.",
        "code": "ORDER_NOT_PAYABLE",
        "reason": "La orden ya fue pagada.",
    }

    r_order_404 = client.get("/typed-order-not-found")
    assert r_order_404.status_code == 404
    assert r_order_404.json() == {
        "detail": "ORDER_NOT_FOUND",
        "code": "ORDER_NOT_FOUND",
        "reason": None,
    }


def test_http_exceptions_return_stable_code_and_preserve_headers() -> None:
    client = TestClient(_create_test_app())

    r401 = client.get("/http-401")
    assert r401.status_code == 401
    assert r401.headers.get("www-authenticate") == "Bearer"
    assert r401.json() == {
        "detail": "Token inválido",
        "code": "UNAUTHORIZED",
        "reason": "Token inválido",
    }

    r403 = client.get("/http-403")
    assert r403.status_code == 403
    assert r403.json() == {
        "detail": "Permisos insuficientes",
        "code": "FORBIDDEN",
        "reason": "Permisos insuficientes",
    }

    r418 = client.get("/http-418")
    assert r418.status_code == 418
    assert r418.json() == {
        "detail": {"raw": "object"},
        "code": "HTTP_ERROR",
        "reason": None,
    }
