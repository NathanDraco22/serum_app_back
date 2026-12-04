"""Policy pura para validaciones de estado y saldo por método en turnos de caja."""

from dataclasses import dataclass
from typing import Mapping

from serum.core.policies.common import PolicyDecision

_VALID_PAYMENT_METHODS = frozenset({"cash", "card", "transfer"})


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, (float, str)):
        return int(value)
    return 0


@dataclass(frozen=True)
class CashShiftBalancePolicy:
    """Evalúa reglas de negocio sobre un turno de caja ya cargado (sin I/O)."""

    shift: Mapping[str, object]

    @property
    def is_open(self) -> bool:
        return self.shift.get("status") == "OPEN"

    def available_balance_for(self, payment_method: str) -> int:
        """Retorna el saldo disponible en centavos para el método indicado."""
        if payment_method == "cash":
            initial = _as_int(self.shift.get("initialBalance"))
            cash_balance = _as_int(self.shift.get("cashBalance"))
            return initial + cash_balance
        return _as_int(self.shift.get(f"{payment_method}Balance"))

    def validate_reversal(
        self,
        payment_method: str,
        amount: int,
    ) -> PolicyDecision:
        """Valida si el turno puede revertir un monto en el método indicado."""
        if not self.is_open:
            return PolicyDecision.deny(
                code="CASH_SHIFT_NOT_OPEN",
                reason="El turno de caja donde se registró la operación ya está cerrado.",
            )

        if payment_method not in _VALID_PAYMENT_METHODS:
            return PolicyDecision.deny(
                code="INVALID_PAYMENT_METHOD",
                reason=f"Método de pago no válido: {payment_method}.",
            )

        if amount <= 0:
            return PolicyDecision.deny(
                code="INVALID_AMOUNT",
                reason="El monto a revertir debe ser mayor a cero.",
            )

        available = self.available_balance_for(payment_method)
        if amount > available:
            return PolicyDecision.deny(
                code="INSUFFICIENT_METHOD_BALANCE",
                reason="El turno de caja no tiene saldo suficiente en el método de pago para revertir la operación.",
            )

        return PolicyDecision.allow()
