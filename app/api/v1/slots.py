from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dishes import get_my_chef_profile
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.dish import Dish
from app.models.slot import Slot, SlotDish
from app.schemas.slot import SlotDishIn, SlotDishOut, SlotIn, SlotOut

router = APIRouter(prefix="/api/v1/slots", tags=["slots"])


async def build_slot_out(session: AsyncSession, slots: list[Slot]) -> list[SlotOut]:
    if not slots:
        return []
    rows = await session.execute(
        select(SlotDish, Dish)
        .join(Dish, Dish.id == SlotDish.dish_id)
        .where(SlotDish.slot_id.in_([s.id for s in slots]))
        .order_by(SlotDish.id)
    )
    by_slot: dict[int, list[SlotDishOut]] = {}
    for slot_dish, dish in rows.all():
        by_slot.setdefault(slot_dish.slot_id, []).append(
            SlotDishOut(
                id=slot_dish.id,
                dish_id=dish.id,
                dish_name=dish.name,
                price_paise=dish.price_paise,
                capacity=slot_dish.capacity,
                booked=slot_dish.booked,
                remaining=slot_dish.capacity - slot_dish.booked,
            )
        )
    return [
        SlotOut(
            id=s.id,
            chef_id=s.chef_id,
            slot_date=s.slot_date,
            meal_type=s.meal_type,
            order_cutoff_at=s.order_cutoff_at,
            dishes=by_slot.get(s.id, []),
        )
        for s in slots
    ]


@router.post("", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
async def create_slot(
    data: SlotIn,
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    if data.order_cutoff_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Order cut-off must be in the future")

    slot = Slot(chef_id=chef.id, **data.model_dump())
    session.add(slot)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="You already have this slot")
    await session.refresh(slot)
    return (await build_slot_out(session, [slot]))[0]


@router.post("/{slot_id}/dishes", response_model=SlotOut, status_code=status.HTTP_201_CREATED)
async def add_dish_to_slot(
    slot_id: int,
    data: SlotDishIn,
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    slot = await session.get(Slot, slot_id)
    if slot is None or slot.chef_id != chef.id:
        raise HTTPException(status_code=404, detail="Slot not found")

    dish = await session.get(Dish, data.dish_id)
    if dish is None or dish.chef_id != chef.id or not dish.is_active:
        raise HTTPException(status_code=404, detail="Dish not found")

    session.add(SlotDish(slot_id=slot.id, dish_id=dish.id, capacity=data.capacity))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Dish already added to this slot")
    return (await build_slot_out(session, [slot]))[0]


@router.get("", response_model=list[SlotOut])
async def list_slots(
    chef_id: int | None = None,
    slot_date: date | None = None,
    session: AsyncSession = Depends(get_session),
):
    query = select(Slot)
    if chef_id is not None:
        query = query.where(Slot.chef_id == chef_id)
    if slot_date is not None:
        query = query.where(Slot.slot_date == slot_date)
    slots = list(await session.scalars(query.order_by(Slot.slot_date, Slot.id)))
    return await build_slot_out(session, slots)
