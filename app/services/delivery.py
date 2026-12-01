from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chef import ChefProfile
from app.models.delivery import Delivery, RiderProfile
from app.models.order import Order


async def create_delivery(session: AsyncSession, order: Order) -> Delivery:
    existing = await session.scalar(
        select(Delivery).where(Delivery.order_id == order.id)
    )
    if existing:
        return existing

    chef = await session.get(ChefProfile, order.chef_id)

    # How many deliveries each rider is carrying right now
    active = (
        select(func.count(Delivery.id))
        .where(
            Delivery.rider_id == RiderProfile.id,
            Delivery.status.in_(("assigned", "picked_up")),
        )
        .correlate(RiderProfile)
        .scalar_subquery()
    )
    # Pick the available rider in the chef's area with the lightest load
    rider = await session.scalar(
        select(RiderProfile)
        .where(
            RiderProfile.is_available.is_(True),
            func.lower(RiderProfile.area) == chef.area.lower(),
        )
        .order_by(active, RiderProfile.id)
        .limit(1)
    )

    delivery = Delivery(
        order_id=order.id,
        rider_id=rider.id if rider else None,
        status="assigned" if rider else "unassigned",
    )
    session.add(delivery)
    await session.commit()
    return delivery
