"""Policy pura para decisiones de negocio sobre órdenes clínicas."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from serum.core.policies.common import PolicyDecision


class OrderContext(Protocol):
    """Contexto mínimo de una orden ya cargada (sin I/O)."""

    @property
    def status(self) -> str: ...
    @property
    def isDeleted(self) -> bool: ...
    @property
    def isBlocked(self) -> bool: ...
    @property
    def totalPrice(self) -> int: ...
    @property
    def paidAmount(self) -> int: ...
    @property
    def results(self) -> Sequence[Any]: ...


def _has_value(result: Any) -> bool:
    value = getattr(result, "resultValue", None)
    return value is not None and str(value).strip() != ""


@dataclass(frozen=True)
class OrderPolicy:
    """Encapsula las reglas de negocio puras sobre el ciclo de vida de una orden."""

    order: OrderContext

    @property
    def is_cancelled(self) -> bool:
        return self.order.status == "cancelled"

    @property
    def is_deleted(self) -> bool:
        return bool(self.order.isDeleted)

    @property
    def is_blocked(self) -> bool:
        return bool(self.order.isBlocked)

    @property
    def is_in_review(self) -> bool:
        return self.order.status == "in_review"

    @property
    def is_completed(self) -> bool:
        return self.order.status == "completed"

    @property
    def has_payments(self) -> bool:
        return self.order.paidAmount > 0

    @property
    def is_fully_paid(self) -> bool:
        return (
            self.order.totalPrice <= 0
            or self.order.paidAmount >= self.order.totalPrice
        )

    @property
    def has_all_results(self) -> bool:
        return bool(self.order.results) and all(
            _has_value(result) for result in self.order.results
        )

    @property
    def has_captured_results(self) -> bool:
        return any(_has_value(result) for result in self.order.results)

    def validate_cancellation(self) -> PolicyDecision:
        """Valida si la orden puede cancelarse/eliminarse."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANNOT_BE_DELETED",
                reason="La orden no puede ser eliminada o ya fue cancelada.",
            )
        return PolicyDecision.allow()

    def validate_payment(self) -> PolicyDecision:
        """Valida si la orden puede recibir un pago."""
        if self.is_blocked:
            return PolicyDecision.deny(
                code="ORDER_IS_BLOCKED",
                reason="La orden está bloqueada por modificación de precio. Requiere autorización.",
            )
        if self.is_cancelled or self.is_deleted or self.is_fully_paid:
            return PolicyDecision.deny(
                code="ORDER_NOT_PAYABLE",
                reason="La orden ya fue pagada, está cancelada o no tiene saldo pendiente.",
            )
        return PolicyDecision.allow()

    def validate_financial_edit(self) -> PolicyDecision:
        """Valida si se pueden modificar ítems, servicios o descuentos de la orden."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANCELLED",
                reason="No se puede modificar una orden cancelada",
            )
        if self.has_payments:
            return PolicyDecision.deny(
                code="ORDER_FINANCIAL_CHANGE_WITH_PAYMENTS",
                reason="No se pueden modificar los valores financieros de una orden con pagos registrados",
            )
        if self.is_completed or self.is_in_review:
            return PolicyDecision.deny(
                code="ORDER_FINANCIAL_CHANGE_NOT_ALLOWED",
                reason="No se pueden modificar los exámenes de una orden completada o en revisión",
            )
        return PolicyDecision.allow()

    def validate_results_edit(self) -> PolicyDecision:
        """Valida si se pueden capturar o editar resultados clínicos de la orden."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANCELLED",
                reason="No se puede modificar una orden cancelada",
            )
        if self.is_blocked:
            return PolicyDecision.deny(
                code="ORDER_IS_BLOCKED",
                reason="La orden está bloqueada por modificación de precio. Requiere autorización.",
            )
        if self.is_completed:
            return PolicyDecision.deny(
                code="ORDER_COMPLETED_REOPEN_REQUIRED",
                reason="Reabra la orden antes de modificar sus resultados",
            )
        return PolicyDecision.allow()

    def validate_patient_change(self) -> PolicyDecision:
        """Valida si se puede reasignar el paciente de la orden."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANCELLED",
                reason="No se puede modificar una orden cancelada",
            )
        if self.has_captured_results:
            return PolicyDecision.deny(
                code="ORDER_HAS_CLINICAL_RESULTS",
                reason="No se puede cambiar el paciente de una orden con resultados clínicos capturados",
            )
        return PolicyDecision.allow()

    def validate_finalization(
        self,
        *,
        require_in_review: bool = True,
        access_level: int | None = None,
        results_override: Sequence[Any] | None = None,
    ) -> PolicyDecision:
        """Valida si la orden puede finalizarse clínicamente."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANCELLED",
                reason="No se puede finalizar una orden cancelada",
            )
        if access_level is not None and access_level < 3:
            return PolicyDecision.deny(
                code="INSUFFICIENT_CLINICAL_ACCESS",
                reason=(
                    "Se requiere nivel de acceso 3 o superior para finalizar "
                    "o reabrir una orden clínica"
                ),
            )
        if require_in_review and not self.is_in_review:
            return PolicyDecision.deny(
                code="ORDER_NOT_IN_REVIEW",
                reason="La orden no está en revisión",
            )
        if self.is_blocked:
            return PolicyDecision.deny(
                code="ORDER_IS_BLOCKED",
                reason=(
                    "La orden está bloqueada por modificación de precio. "
                    "Requiere autorización antes de finalizarse."
                ),
            )
        effective_results = (
            results_override if results_override is not None else self.order.results
        )
        results_complete = bool(effective_results) and all(
            _has_value(result) for result in effective_results
        )
        if not results_complete:
            return PolicyDecision.deny(
                code="ORDER_RESULTS_INCOMPLETE",
                reason="Todos los resultados deben estar capturados para finalizar la orden",
            )
        return PolicyDecision.allow()

    def validate_reopen(self, *, access_level: int | None = None) -> PolicyDecision:
        """Valida si la orden finalizada puede reabrirse para revisión."""
        if self.is_cancelled or self.is_deleted:
            return PolicyDecision.deny(
                code="ORDER_CANCELLED",
                reason="No se puede reabrir una orden cancelada",
            )
        if access_level is not None and access_level < 3:
            return PolicyDecision.deny(
                code="INSUFFICIENT_CLINICAL_ACCESS",
                reason=(
                    "Se requiere nivel de acceso 3 o superior para finalizar "
                    "o reabrir una orden clínica"
                ),
            )
        if not self.is_completed:
            return PolicyDecision.deny(
                code="ORDER_NOT_COMPLETED",
                reason="Solo se pueden reabrir órdenes finalizadas",
            )
        if self.is_blocked:
            return PolicyDecision.deny(
                code="ORDER_IS_BLOCKED",
                reason="La orden está bloqueada y no puede reabrirse",
            )
        if not self.order.results:
            return PolicyDecision.deny(
                code="ORDER_NO_RESULTS_TO_REOPEN",
                reason="La orden no tiene resultados clínicos para reabrir",
            )
        return PolicyDecision.allow()

    def can_cancel(self) -> bool:
        return self.validate_cancellation().allowed

    def can_pay(self) -> bool:
        return self.validate_payment().allowed

    def can_edit_financials(self) -> bool:
        return self.validate_financial_edit().allowed

    def can_edit_results(self) -> bool:
        return self.validate_results_edit().allowed

    def can_edit_patient(self) -> bool:
        return self.validate_patient_change().allowed

    def can_finalize(self, *, access_level: int = 3) -> bool:
        return self.validate_finalization(access_level=access_level).allowed

    def can_reopen(self, *, access_level: int = 3) -> bool:
        return self.validate_reopen(access_level=access_level).allowed

    def can_approve(self) -> bool:
        return self.is_blocked and not self.is_cancelled and not self.is_deleted

    def can_edit_doctor(self) -> bool:
        return not self.is_completed and not self.is_cancelled and not self.is_deleted
