from types import SimpleNamespace

import pytest

from serum.core.policies import OrderPolicy


def _make_order(
    *,
    status: str = "pending",
    is_deleted: bool = False,
    is_blocked: bool = False,
    total_price: int = 10000,
    paid_amount: int = 0,
    results: list[object] | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        status=status,
        isDeleted=is_deleted,
        isBlocked=is_blocked,
        totalPrice=total_price,
        paidAmount=paid_amount,
        results=results if results is not None else [],
    )


def _result(value: str | None) -> SimpleNamespace:
    return SimpleNamespace(resultValue=value)


@pytest.mark.parametrize(
    ("status", "is_deleted", "expected_allowed", "expected_code"),
    [
        ("pending", False, True, None),
        ("in_review", False, True, None),
        ("completed", False, True, None),
        ("cancelled", False, False, "ORDER_CANNOT_BE_DELETED"),
        ("pending", True, False, "ORDER_CANNOT_BE_DELETED"),
        ("cancelled", True, False, "ORDER_CANNOT_BE_DELETED"),
    ],
)
def test_validate_cancellation_matrix(
    status: str,
    is_deleted: bool,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(_make_order(status=status, is_deleted=is_deleted))
    decision = policy.validate_cancellation()

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_cancel() is expected_allowed


@pytest.mark.parametrize(
    (
        "status",
        "is_deleted",
        "is_blocked",
        "total_price",
        "paid_amount",
        "expected_allowed",
        "expected_code",
    ),
    [
        ("pending", False, False, 10000, 0, True, None),
        ("pending", False, False, 10000, 4000, True, None),
        ("in_review", False, False, 10000, 0, True, None),
        ("completed", False, False, 10000, 5000, True, None),
        ("pending", False, True, 10000, 0, False, "ORDER_IS_BLOCKED"),
        ("cancelled", False, False, 10000, 0, False, "ORDER_NOT_PAYABLE"),
        ("pending", True, False, 10000, 0, False, "ORDER_NOT_PAYABLE"),
        ("pending", False, False, 10000, 10000, False, "ORDER_NOT_PAYABLE"),
        ("pending", False, False, 0, 0, False, "ORDER_NOT_PAYABLE"),
    ],
)
def test_validate_payment_matrix(
    status: str,
    is_deleted: bool,
    is_blocked: bool,
    total_price: int,
    paid_amount: int,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(
            status=status,
            is_deleted=is_deleted,
            is_blocked=is_blocked,
            total_price=total_price,
            paid_amount=paid_amount,
        )
    )
    decision = policy.validate_payment()

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_pay() is expected_allowed


@pytest.mark.parametrize(
    ("status", "is_deleted", "paid_amount", "expected_allowed", "expected_code"),
    [
        ("pending", False, 0, True, None),
        ("cancelled", False, 0, False, "ORDER_CANCELLED"),
        ("pending", True, 0, False, "ORDER_CANCELLED"),
        ("pending", False, 1000, False, "ORDER_FINANCIAL_CHANGE_WITH_PAYMENTS"),
        ("in_review", False, 0, False, "ORDER_FINANCIAL_CHANGE_NOT_ALLOWED"),
        ("completed", False, 0, False, "ORDER_FINANCIAL_CHANGE_NOT_ALLOWED"),
    ],
)
def test_validate_financial_edit_matrix(
    status: str,
    is_deleted: bool,
    paid_amount: int,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(status=status, is_deleted=is_deleted, paid_amount=paid_amount)
    )
    decision = policy.validate_financial_edit()

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_edit_financials() is expected_allowed


@pytest.mark.parametrize(
    ("status", "is_deleted", "is_blocked", "expected_allowed", "expected_code"),
    [
        ("pending", False, False, True, None),
        ("in_review", False, False, True, None),
        ("cancelled", False, False, False, "ORDER_CANCELLED"),
        ("pending", True, False, False, "ORDER_CANCELLED"),
        ("pending", False, True, False, "ORDER_IS_BLOCKED"),
        ("completed", False, False, False, "ORDER_COMPLETED_REOPEN_REQUIRED"),
    ],
)
def test_validate_results_edit_matrix(
    status: str,
    is_deleted: bool,
    is_blocked: bool,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(status=status, is_deleted=is_deleted, is_blocked=is_blocked)
    )
    decision = policy.validate_results_edit()

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_edit_results() is expected_allowed


@pytest.mark.parametrize(
    ("status", "is_deleted", "results", "expected_allowed", "expected_code"),
    [
        ("pending", False, [], True, None),
        ("pending", False, [_result(None), _result("  ")], True, None),
        ("pending", False, [_result("95")], False, "ORDER_HAS_CLINICAL_RESULTS"),
        ("in_review", False, [_result("Positivo")], False, "ORDER_HAS_CLINICAL_RESULTS"),
        ("cancelled", False, [], False, "ORDER_CANCELLED"),
        ("pending", True, [], False, "ORDER_CANCELLED"),
    ],
)
def test_validate_patient_change_matrix(
    status: str,
    is_deleted: bool,
    results: list[object],
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(status=status, is_deleted=is_deleted, results=results)
    )
    decision = policy.validate_patient_change()

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_edit_patient() is expected_allowed


@pytest.mark.parametrize(
    (
        "status",
        "is_deleted",
        "is_blocked",
        "results",
        "require_in_review",
        "access_level",
        "expected_allowed",
        "expected_code",
    ),
    [
        ("in_review", False, False, [_result("95")], True, 3, True, None),
        ("pending", False, False, [_result("95")], False, 3, True, None),
        ("cancelled", False, False, [_result("95")], True, 3, False, "ORDER_CANCELLED"),
        ("in_review", True, False, [_result("95")], True, 3, False, "ORDER_CANCELLED"),
        ("in_review", False, False, [_result("95")], True, 2, False, "INSUFFICIENT_CLINICAL_ACCESS"),
        ("pending", False, False, [_result("95")], True, 3, False, "ORDER_NOT_IN_REVIEW"),
        ("in_review", False, True, [_result("95")], True, 3, False, "ORDER_IS_BLOCKED"),
        ("in_review", False, False, [], True, 3, False, "ORDER_RESULTS_INCOMPLETE"),
        ("in_review", False, False, [_result("95"), _result(" ")], True, 3, False, "ORDER_RESULTS_INCOMPLETE"),
    ],
)
def test_validate_finalization_matrix(
    status: str,
    is_deleted: bool,
    is_blocked: bool,
    results: list[object],
    require_in_review: bool,
    access_level: int,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(
            status=status,
            is_deleted=is_deleted,
            is_blocked=is_blocked,
            results=results,
        )
    )
    decision = policy.validate_finalization(
        require_in_review=require_in_review,
        access_level=access_level,
    )

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code


@pytest.mark.parametrize(
    (
        "status",
        "is_deleted",
        "is_blocked",
        "results",
        "access_level",
        "expected_allowed",
        "expected_code",
    ),
    [
        ("completed", False, False, [_result("95")], 3, True, None),
        ("cancelled", False, False, [_result("95")], 3, False, "ORDER_CANCELLED"),
        ("completed", True, False, [_result("95")], 3, False, "ORDER_CANCELLED"),
        ("completed", False, False, [_result("95")], 2, False, "INSUFFICIENT_CLINICAL_ACCESS"),
        ("in_review", False, False, [_result("95")], 3, False, "ORDER_NOT_COMPLETED"),
        ("completed", False, True, [_result("95")], 3, False, "ORDER_IS_BLOCKED"),
        ("completed", False, False, [], 3, False, "ORDER_NO_RESULTS_TO_REOPEN"),
    ],
)
def test_validate_reopen_matrix(
    status: str,
    is_deleted: bool,
    is_blocked: bool,
    results: list[object],
    access_level: int,
    expected_allowed: bool,
    expected_code: str | None,
) -> None:
    policy = OrderPolicy(
        _make_order(
            status=status,
            is_deleted=is_deleted,
            is_blocked=is_blocked,
            results=results,
        )
    )
    decision = policy.validate_reopen(access_level=access_level)

    assert decision.allowed is expected_allowed
    assert decision.code == expected_code
    assert policy.can_reopen(access_level=access_level) is expected_allowed


@pytest.mark.parametrize(
    ("status", "is_deleted", "is_blocked", "expected_approve", "expected_doctor"),
    [
        ("pending", False, True, True, True),
        ("pending", False, False, False, True),
        ("completed", False, False, False, False),
        ("cancelled", False, True, False, False),
        ("pending", True, True, False, False),
    ],
)
def test_can_approve_and_edit_doctor_matrix(
    status: str,
    is_deleted: bool,
    is_blocked: bool,
    expected_approve: bool,
    expected_doctor: bool,
) -> None:
    policy = OrderPolicy(
        _make_order(status=status, is_deleted=is_deleted, is_blocked=is_blocked)
    )

    assert policy.can_approve() is expected_approve
    assert policy.can_edit_doctor() is expected_doctor
