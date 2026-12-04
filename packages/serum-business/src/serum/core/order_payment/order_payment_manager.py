import asyncio

from pymongo.errors import OperationFailure

from serum.repos.v1.common.models.user_info import UserInfo
from serum.repos.v1.orders import OrderInDb, OrdersRepository
from serum.core.exceptions import OrderNotFound, OrderAlreadyPaid, OrderIsBlocked
from serum.core.policies import OrderPolicy

from .order_payment import OrderPayIntent
from .process_cancel_order import process_cancel_order
from .process_order_payment import process_order_payment


class OrderPaymentManager:
    def __init__(self) -> None:
        self.orders_repo = OrdersRepository.get_instance()

    async def pay_order(self, pay_intent: OrderPayIntent) -> OrderInDb:
        order = await self.orders_repo.get_order_by_id(pay_intent.orderId)
        if order is None:
            raise OrderNotFound()
        decision = OrderPolicy(order).validate_payment()
        if not decision.allowed:
            if decision.code == "ORDER_IS_BLOCKED":
                raise OrderIsBlocked(decision.reason)
            raise OrderAlreadyPaid(decision.reason)

        max_retries = 3
        for _ in range(max_retries):
            try:
                return await process_order_payment(pay_intent=pay_intent)
            except OperationFailure as e:
                if e.code == 112:
                    await asyncio.sleep(0.3)
                else:
                    raise

        raise RuntimeError("Server is too busy, try again later")

    async def cancel_order_with_reversal(
        self,
        order_id: str,
        reason: str,
        cancelled_by: UserInfo | None = None,
    ) -> OrderInDb:
        max_retries = 3
        for _ in range(max_retries):
            try:
                return await process_cancel_order(
                    order_id=order_id,
                    reason=reason,
                    cancelled_by=cancelled_by,
                )
            except OperationFailure as e:
                if e.code == 112:
                    await asyncio.sleep(0.3)
                else:
                    raise

        raise RuntimeError("Server is too busy, try again later")
