import pytest

from api.v1.cash_movements.cash_movements_controller import (
    CashMovementsController,
)
from serum.repos.v1.common.filter_params import CashMovementFilterParams
from serum.serum_config import SerumContext, serumCtx


class _StubCashMovementsRepo:
    def __init__(self) -> None:
        self.received_params: CashMovementFilterParams | None = None

    async def get_all_cash_movements(
        self, query_params: CashMovementFilterParams
    ) -> list:
        self.received_params = query_params
        return []


@pytest.mark.asyncio
async def test_get_all_cash_movements_defaults_to_context_branch() -> None:
    repo = _StubCashMovementsRepo()
    controller = CashMovementsController(cash_movements_repo=repo)  # type: ignore[arg-type]

    token = serumCtx.set(
        SerumContext(businessNickname="demo", branchId="branch-ctx")
    )
    try:
        await controller.get_all_cash_movements(CashMovementFilterParams())
        assert repo.received_params is not None
        assert repo.received_params.branchId == "branch-ctx"
    finally:
        serumCtx.reset(token)


@pytest.mark.asyncio
async def test_get_all_cash_movements_all_branches_skips_context_branch() -> None:
    repo = _StubCashMovementsRepo()
    controller = CashMovementsController(cash_movements_repo=repo)  # type: ignore[arg-type]

    token = serumCtx.set(
        SerumContext(businessNickname="demo", branchId="branch-ctx")
    )
    try:
        await controller.get_all_cash_movements(
            CashMovementFilterParams(allBranches=True)
        )
        assert repo.received_params is not None
        assert repo.received_params.branchId is None
    finally:
        serumCtx.reset(token)
