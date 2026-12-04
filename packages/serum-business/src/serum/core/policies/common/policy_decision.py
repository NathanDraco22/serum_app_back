"""Resultado puro de validación de negocio para Policy Objects."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyDecision:
    """Representa si una regla de negocio permite o rechaza una acción."""

    allowed: bool
    code: str | None = None
    reason: str | None = None

    @classmethod
    def allow(cls) -> "PolicyDecision":
        return cls(allowed=True)

    @classmethod
    def deny(cls, code: str, reason: str) -> "PolicyDecision":
        return cls(allowed=False, code=code, reason=reason)
