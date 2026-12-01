from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.api.v1.orders import notify
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.delivery import Delivery, RiderProfile
from app.models.order import Order
from app.models.user import User
from app.schemas.delivery import AvailabilityIn, DeliveryOut, RiderIn, RiderOut
from app.services.order_flow import change_status
from app.services.ordering import OrderError, get_order_out

router = APIRouter(prefix="/api/v1", tags=["riders"])


async def get_my_rider(
    user: User = Depends(require_role("rider")),
    session: AsyncSession = Depends(get_session),
) -> RiderProfile:
    rider = await session.scalar(
        select(RiderProfile).where(RiderProfile.user_id == user.id)
    )
    if rider is None:
        raise HTTPException(status_code=400, detail="Create your rider profile first")
    return rider


async def delivery_out(session: AsyncSession, d: Delivery) -> DeliveryOut:
    order = await session.get(Order, d.order_id)
    chef = await session.get(ChefProfile, order.chef_id)
    return DeliveryOut(
        id=d.id,
        order_id=d.order_id,
        status=d.status,
        rider_id=d.rider_id,
        kitchen_name=chef.kitchen_name,
        pickup_address=chef.address,
        delivery_address=order.delivery_address,
        area=chef.area,
        total_paise=order.total_paise,
    )


async def get_own_delivery(
    session: AsyncSession, delivery_id: int, rider: RiderProfile
) -> Delivery:
    d = await session.get(Delivery, delivery_id)
    if d is None or d.rider_id != rider.id:
        raise HTTPException(status_code=404, detail="Delivery not found")
    return d


@router.post("/riders/profile", response_model=RiderOut, status_code=status.HTTP_201_CREATED)
async def create_rider_profile(
    data: RiderIn,
    user: User = Depends(require_role("rider")),
    session: AsyncSession = Depends(get_session),
):
    existing = await session.scalar(
        select(RiderProfile).where(RiderProfile.user_id == user.id)
    )
    if existing:
        raise HTTPException(status_code=409, detail="Rider profile already exists")
    rider = RiderProfile(user_id=user.id, area=data.area)
    session.add(rider)
    await session.commit()
    await session.refresh(rider)
    return rider


@router.patch("/riders/availability", response_model=RiderOut)
async def set_availability(
    data: AvailabilityIn,
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    rider.is_available = data.is_available
    await session.commit()
    await session.refresh(rider)
    return rider


@router.get("/deliveries/mine", response_model=list[DeliveryOut])
async def my_deliveries(
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    rows = await session.scalars(
        select(Delivery)
        .where(
            Delivery.rider_id == rider.id,
            Delivery.status.in_(("assigned", "picked_up")),
        )
        .order_by(Delivery.id)
    )
    return [await delivery_out(session, d) for d in rows]


@router.get("/deliveries/unassigned", response_model=list[DeliveryOut])
async def unassigned_deliveries(
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    rows = await session.scalars(
        select(Delivery)
        .join(Order, Order.id == Delivery.order_id)
        .join(ChefProfile, ChefProfile.id == Order.chef_id)
        .where(
            Delivery.status == "unassigned",
            func.lower(ChefProfile.area) == rider.area.lower(),
        )
        .order_by(Delivery.id)
    )
    return [await delivery_out(session, d) for d in rows]


@router.post("/deliveries/{delivery_id}/claim", response_model=DeliveryOut)
async def claim_delivery(
    delivery_id: int,
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    d = await session.get(Delivery, delivery_id)
    if d is None:
        raise HTTPException(status_code=404, detail="Delivery not found")

    # Atomic claim: only one rider can win, even if two click at the same instant.
    result = await session.execute(
        update(Delivery)
        .where(Delivery.id == delivery_id, Delivery.rider_id.is_(None))
        .values(rider_id=rider.id, status="assigned")
        .returning(Delivery.id)
        .execution_options(synchronize_session=False)
    )
    if result.first() is None:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Already taken by another rider")
    await session.commit()
    await session.refresh(d)
    return await delivery_out(session, d)


@router.post("/deliveries/{delivery_id}/pickup", response_model=DeliveryOut)
async def pickup(
    delivery_id: int,
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    d = await get_own_delivery(session, delivery_id, rider)
    if d.status != "assigned":
        raise HTTPException(status_code=400, detail=f"Delivery is already {d.status}")
    order = await session.get(Order, d.order_id)

    d.status = "picked_up"
    d.picked_at = datetime.now(timezone.utc)
    try:
        order = await change_status(session, order, "out_for_delivery", actor="rider")
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    await notify(await get_order_out(session, order), "order.status")
    return await delivery_out(session, d)


@router.post("/deliveries/{delivery_id}/deliver", response_model=DeliveryOut)
async def deliver(
    delivery_id: int,
    rider: RiderProfile = Depends(get_my_rider),
    session: AsyncSession = Depends(get_session),
):
    d = await get_own_delivery(session, delivery_id, rider)
    if d.status != "picked_up":
        raise HTTPException(status_code=400, detail="Pick up the order first")
    order = await session.get(Order, d.order_id)

    d.status = "delivered"
    d.delivered_at = datetime.now(timezone.utc)
    try:
        order = await change_status(session, order, "delivered", actor="rider")
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    await notify(await get_order_out(session, order), "order.status")
    return await delivery_out(session, d)
