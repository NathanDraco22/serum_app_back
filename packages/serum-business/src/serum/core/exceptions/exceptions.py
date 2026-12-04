"""Jerarquía de excepciones de dominio con código estable y motivo humano."""


class AppException(Exception):
    """Base de todas las excepciones de dominio."""

    default_code: str = "APP_ERROR"

    def __init__(
        self,
        code: str | None = None,
        reason: str | None = None,
    ) -> None:
        self.code = code or self.default_code
        self.reason = reason
        message = f"{self.code}: {reason}" if reason else self.code
        super().__init__(message)


class NotFoundException(AppException):
    """Recurso no encontrado (HTTP 404)."""

    default_code = "NOT_FOUND"


class DuplicateException(AppException):
    """Entidad duplicada (HTTP 409)."""

    default_code = "DUPLICATE_ENTITY"


class BusinessRuleException(AppException):
    """Violación de regla de negocio (HTTP 400)."""

    default_code = "BUSINESS_RULE_VIOLATION"


class UnauthorizedException(AppException):
    """Autenticación fallida (HTTP 401)."""

    default_code = "UNAUTHORIZED"


class _TypedDomainException(AppException):
    """Mixin para excepciones tipadas que fijan su propio ``default_code``."""

    default_code: str

    def __init__(self, reason: str | None = None) -> None:
        super().__init__(code=self.default_code, reason=reason)


class CashRegisterAlreadyOpen(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_REGISTER_ALREADY_OPEN"


class CashRegisterNotFound(_TypedDomainException, NotFoundException):
    default_code = "CASH_REGISTER_NOT_FOUND"


class CashRegisterNotOpen(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_REGISTER_NOT_OPEN"


class CashRegisterAlreadyClosed(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_REGISTER_ALREADY_CLOSED"


class ConceptRequired(_TypedDomainException, BusinessRuleException):
    default_code = "CONCEPT_REQUIRED"


class InsufficientMethodBalance(_TypedDomainException, BusinessRuleException):
    default_code = "INSUFFICIENT_METHOD_BALANCE"


class InvalidPaymentMethod(_TypedDomainException, BusinessRuleException):
    default_code = "INVALID_PAYMENT_METHOD"


class OrderNotFound(_TypedDomainException, NotFoundException):
    default_code = "ORDER_NOT_FOUND"


class OrderAlreadyPaid(_TypedDomainException, BusinessRuleException):
    default_code = "ORDER_NOT_PAYABLE"


class CashShiftAlreadyOpen(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_SHIFT_ALREADY_OPEN"


class CashShiftNotFound(_TypedDomainException, NotFoundException):
    default_code = "CASH_SHIFT_NOT_FOUND"


class CashShiftNotOpen(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_SHIFT_NOT_OPEN"


class CashShiftAlreadyClosed(_TypedDomainException, BusinessRuleException):
    default_code = "CASH_SHIFT_ALREADY_CLOSED"


class OrderCannotBeDeleted(_TypedDomainException, BusinessRuleException):
    default_code = "ORDER_CANNOT_BE_DELETED"


class OrderHasPayments(_TypedDomainException, BusinessRuleException):
    default_code = "ORDER_HAS_PAYMENTS"


class OrderHasClinicalResults(_TypedDomainException, BusinessRuleException):
    default_code = "ORDER_HAS_CLINICAL_RESULTS"


class InvalidMovementType(_TypedDomainException, BusinessRuleException):
    default_code = "INVALID_MOVEMENT_TYPE"


class InvalidAmount(_TypedDomainException, BusinessRuleException):
    default_code = "INVALID_AMOUNT"


class CashMovementNotFound(_TypedDomainException, NotFoundException):
    default_code = "CASH_MOVEMENT_NOT_FOUND"


class OrderIsBlocked(_TypedDomainException, BusinessRuleException):
    default_code = "ORDER_IS_BLOCKED"


class InvalidPatientDemographics(_TypedDomainException, BusinessRuleException):
    default_code = "INVALID_PATIENT_DEMOGRAPHICS"
