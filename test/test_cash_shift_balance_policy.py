"""Pruebas unitarias puras para CashShiftBalancePolicy (sin MongoDB ni FastAPI)."""

import pytest
from serum.core.policies import CashShiftBalancePolicy


@pytest.mark.parametrize(
    "status,payment_method,initial_balance,cash_balance,card_balance,amount,expected_allowed,expected_code",
    [
        ("OPEN", "cash", 1000, 500, 0, 1500, True, None),
        ("OPEN", "cash", 1000, 500, 0, 1501, False, "INSUFFICIENT_METHOD_BALANCE"),
        ("CLOSED", "cash", 1000, 500, 0, 100, False, "CASH_SHIFT_NOT_OPEN"),
        ("OPEN", "card", 0, 0, 2000, 2000, True, None),
        ("OPEN", "card", 0, 0, 2000, 2001, False, "INSUFFICIENT_METHOD_BALANCE"),
        ("OPEN", "transfer", 0, 0, 0, 100, False, "INSUFFICIENT_METHOD_BALANCE"),
        ("OPEN", "crypto", 0, 0, 0, 100, False, "INVALID_PAYMENT_METHOD"),
        ("OPEN", "cash", 1000, 0, 0, 0, False, "INVALID_AMOUNT"),
    ],
)
def test_cash_shift_balance_policy_matrix(
    status: str,
    payment_method: str,
    initial_balance: int,
    cash_balance: int,
    card_balance: int,
    amount: int,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    shift = {
        "status": status,
        "initialBalance": initial_balance,
        "cashBalance": cash_balance,
        "cardBalance": card_balance,
        "transferBalance": 0,
    }

    decision = CashShiftBalancePolicy(shift).validate_reversal(
        payment_method=payment_method,
        amount=amount,
    )

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
