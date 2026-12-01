from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.order import Order, OrderEvent, OrderItem
from app.models.slot import Slot, SlotDish
from app.models.user import User
from app.schemas.order import OrderIn, OrderItemOut, OrderOut
from app.services.wallet import pay_for_order


class OrderError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


async def get_order_out(session: AsyncSession, order: Order) -> OrderOut:
    items = await session.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id).order_by(OrderItem.id)
    )
    return OrderOut(
        id=order.id,
        customer_id=order.customer_id,
        chef_id=order.chef_id,
        slot_id=order.slot_id,
        status=order.status,
        total_paise=order.total_paise,
        delivery_address=order.delivery_address,
        created_at=order.created_at,
        items=[
            OrderItemOut(
                slot_dish_id=i.slot_dish_id,
                dish_name=i.dish_name,
                qty=i.qty,
                unit_price_paise=i.unit_price_paise,
            )
            for i in items
        ],
    )


async def _find_by_key(session: AsyncSession, customer_id: int, key: str) -> Order | None:
    return await session.scalar(
        select(Order).where(
            Order.customer_id == customer_id, Order.idempotency_key == key
        )
    )


async def place_order(
    session: AsyncSession,
    customer: User,
    data: OrderIn,
    idempotency_key: str | None,
) -> OrderOut:
    # 1. Same request sent twice (double click, retry)? Return the first order.
    if idempotency_key:
        existing = await _find_by_key(session, customer.id, idempotency_key)
        if existing:
            return await get_order_out(session, existing)

    # 2. Slot must exist and still be open for orders.
    slot = await session.get(Slot, data.slot_id)
    if slot is None:
        raise OrderError(404, "Slot not found")
    if slot.order_cutoff_at <= datetime.now(timezone.utc):
        raise OrderError(400, "Ordering for this slot is closed")

    # 3. Merge duplicate lines and process in a fixed order (avoids deadlocks).
    wanted: dict[int, int] = defaultdict(int)
    for item in data.items:
        wanted[item.slot_dish_id] += item.qty

    lines = []
    total = 0
    for slot_dish_id in sorted(wanted):
        qty = wanted[slot_dish_id]

        row = await session.execute(
            select(SlotDish, Dish)
            .join(Dish, Dish.id == SlotDish.dish_id)
            .where(SlotDish.id == slot_dish_id, SlotDish.slot_id == slot.id)
        )
        found = row.first()
        if found is None:
            raise OrderError(404, f"Item {slot_dish_id} is not part of this slot")
        _, dish = found
        if not dish.is_active:
            raise OrderError(400, f"{dish.name} is no longer available")

        # 4. THE KEY STEP: one atomic statement. The database checks the limit
        #    and increments in the same instant, so two customers can never
        #    both take the last portion.
        reserved = await session.execute(
            update(SlotDish)
            .where(
                SlotDish.id == slot_dish_id,
                SlotDish.booked + qty <= SlotDish.capacity,
            )
            .values(booked=SlotDish.booked + qty)
            .returning(SlotDish.id)
            .execution_options(synchronize_session=False)
        )
        if reserved.first() is None:
            raise OrderError(409, f"Sold out: {dish.name}")

        lines.append((slot_dish_id, dish.name, qty, dish.price_paise))
        total += qty * dish.price_paise

    # 5. Create the order in the SAME transaction as the reservations.
    order = Order(
        customer_id=customer.id,
        chef_id=slot.chef_id,
        slot_id=slot.id,
        status="placed",
        total_paise=total,
        delivery_address=data.delivery_address,
        idempotency_key=idempotency_key,
    )
    session.add(order)
    try:
        await session.flush()
    except IntegrityError:
        # Two identical requests raced. Undo this one's reservation, return the first.
        await session.rollback()
        if idempotency_key:
            existing = await _find_by_key(session, customer.id, idempotency_key)
            if existing:
                return await get_order_out(session, existing)
        raise OrderError(409, "Duplicate order")

    # 6. Take payment from the customer's wallet into escrow. If the balance is
    #    too low, the caller rolls back, which also releases the reserved portions.
    if not await pay_for_order(session, customer.id, order.id, total):
        raise OrderError(402, "Insufficient wallet balance. Top up your wallet first.")

    session.add_all(
        OrderItem(
            order_id=order.id,
            slot_dish_id=sd_id,
            dish_name=name,
            qty=qty,
            unit_price_paise=price,
        )
        for sd_id, name, qty, price in lines
    )
    session.add(OrderEvent(order_id=order.id, status="placed"))
    await session.commit()  # reservations + order + payment + items: all or nothing
    return await get_order_out(session, order)
