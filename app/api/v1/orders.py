from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.api.v1.dishes import get_my_chef_profile
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.order import Order
from app.models.user import User
from app.realtime.pubsub import publish
from app.schemas.order import OrderIn, OrderOut
from app.schemas.order_status import StatusIn
from app.services.order_flow import change_status
from app.services.ordering import OrderError, get_order_out, place_order

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


async def notify(order: OrderOut, event: str) -> None:
    payload = {"type": event, "order": order.model_dump(mode="json")}
    await publish(f"chef:{order.chef_id}", payload)
    await publish(f"customer:{order.customer_id}", payload)


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderIn,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    try:
        order = await place_order(session, user, data, idempotency_key)
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    await notify(order, "order.placed")
    return order


@router.get("/mine", response_model=list[OrderOut])
async def my_orders(
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    orders = await session.scalars(
        select(Order).where(Order.customer_id == user.id).order_by(Order.id.desc())
    )
    return [await get_order_out(session, o) for o in orders]


@router.get("/chef", response_model=list[OrderOut])
async def chef_orders(
    order_status: str | None = Query(default=None, alias="status"),
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    query = select(Order).where(Order.chef_id == chef.id)
    if order_status:
        query = query.where(Order.status == order_status)
    orders = await session.scalars(query.order_by(Order.id.desc()))
    return [await get_order_out(session, o) for o in orders]


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    order = await session.get(Order, order_id)
    if order is None or order.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    return await get_order_out(session, order)


@router.patch("/{order_id}/status", response_model=OrderOut)
async def update_status(
    order_id: int,
    data: StatusIn,
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    order = await session.get(Order, order_id)
    if order is None or order.chef_id != chef.id:
        raise HTTPException(status_code=404, detail="Order not found")
    try:
        order = await change_status(session, order, data.status)
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    out = await get_order_out(session, order)
    await notify(out, "order.status")
    return out


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(
    order_id: int,
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    order = await session.get(Order, order_id)
    if order is None or order.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != "placed":
        raise HTTPException(
            status_code=400, detail="You can only cancel before the chef accepts"
        )
    try:
        order = await change_status(session, order, "cancelled")
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    out = await get_order_out(session, order)
    await notify(out, "order.status")
    return out
