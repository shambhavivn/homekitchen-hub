from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderEvent, OrderItem
from app.models.slot import SlotDish
from app.services.delivery import create_delivery
from app.services.ordering import OrderError
from app.services.wallet import refund_order, settle_order

ALLOWED = {
    "placed": {"accepted", "cancelled"},
    "accepted": {"cooking", "cancelled"},
    "cooking": {"ready"},
    "ready": {"out_for_delivery"},
    "out_for_delivery": {"delivered"},
}

# Who is allowed to set which status
ACTOR_CAN_SET = {
    "chef": {"accepted", "cooking", "ready", "cancelled"},
    "rider": {"out_for_delivery", "delivered"},
}


async def change_status(
    session: AsyncSession, order: Order, new_status: str, actor: str = "chef"
) -> Order:
    if new_status not in ACTOR_CAN_SET.get(actor, set()):
        if actor == "chef":
            raise OrderError(403, "Riders handle pickup and delivery")
        raise OrderError(403, "Chefs handle cooking and preparation")

    if new_status not in ALLOWED.get(order.status, set()):
        raise OrderError(400, f"Cannot move order from {order.status} to {new_status}")

    # Atomic: only succeeds if the status is still what we read a moment ago.
    result = await session.execute(
        update(Order)
        .where(Order.id == order.id, Order.status == order.status)
        .values(status=new_status)
        .returning(Order.id)
        .execution_options(synchronize_session=False)
    )
    if result.first() is None:
        raise OrderError(409, "Order was changed by someone else, please refresh")

    if new_status == "cancelled":
        # Give the reserved portions back so other customers can order them.
        items = await session.scalars(
            select(OrderItem).where(OrderItem.order_id == order.id)
        )
        for item in items:
            await session.execute(
                update(SlotDish)
                .where(SlotDish.id == item.slot_dish_id)
                .values(booked=SlotDish.booked - item.qty)
                .execution_options(synchronize_session=False)
            )
        await refund_order(session, order)  # money goes back to the customer

    if new_status == "delivered":
        await settle_order(session, order)  # chef earning + platform commission

    session.add(OrderEvent(order_id=order.id, status=new_status))
    await session.commit()
    await session.refresh(order)

    if new_status == "ready":
        await create_delivery(session, order)  # auto-assign a rider
    return order
