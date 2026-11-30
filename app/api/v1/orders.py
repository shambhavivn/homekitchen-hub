from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.db import get_session
from app.models.order import Order
from app.models.user import User
from app.schemas.order import OrderIn, OrderOut
from app.services.ordering import OrderError, get_order_out, place_order

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    data: OrderIn,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    try:
        return await place_order(session, user, data, idempotency_key)
    except OrderError as e:
        await session.rollback()
        raise HTTPException(status_code=e.status_code, detail=e.detail)


@router.get("/mine", response_model=list[OrderOut])
async def my_orders(
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    orders = await session.scalars(
        select(Order).where(Order.customer_id == user.id).order_by(Order.id.desc())
    )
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
