from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.dish import Dish
from app.models.user import User
from app.schemas.chef import (
    ChefProfileIn,
    ChefProfileOut,
    KitchenCardOut,
    KitchenDetailOut,
)
from app.schemas.dish import DishOut

router = APIRouter(prefix="/api/v1/chefs", tags=["chefs"])


@router.post("/profile", response_model=ChefProfileOut, status_code=status.HTTP_201_CREATED)
async def create_profile(
    data: ChefProfileIn,
    user: User = Depends(require_role("chef")),
    session: AsyncSession = Depends(get_session),
):
    existing = await session.scalar(
        select(ChefProfile).where(ChefProfile.user_id == user.id)
    )
    if existing:
        raise HTTPException(status_code=409, detail="Chef profile already exists")

    profile = ChefProfile(user_id=user.id, **data.model_dump())
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


@router.get("/me", response_model=ChefProfileOut)
async def my_profile(
    user: User = Depends(require_role("chef")),
    session: AsyncSession = Depends(get_session),
):
    profile = await session.scalar(
        select(ChefProfile).where(ChefProfile.user_id == user.id)
    )
    if profile is None:
        raise HTTPException(status_code=404, detail="Create your chef profile first")
    return profile


@router.get("", response_model=list[KitchenCardOut])
async def list_kitchens(
    area: str | None = None,
    cuisine: str | None = None,
    q: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    query = select(ChefProfile).where(ChefProfile.is_active.is_(True))
    if area:
        query = query.where(ChefProfile.area.ilike(area))
    if cuisine:
        query = query.where(ChefProfile.cuisine.ilike(cuisine))
    if q:
        like = f"%{q.strip()}%"
        by_dish = select(Dish.chef_id).where(
            Dish.is_active.is_(True), Dish.name.ilike(like)
        )
        query = query.where(
            or_(
                ChefProfile.kitchen_name.ilike(like),
                ChefProfile.cuisine.ilike(like),
                ChefProfile.id.in_(by_dish),
            )
        )
    chefs = list(await session.scalars(query.order_by(ChefProfile.id)))

    prices: dict[int, int] = {}
    if chefs:
        rows = await session.execute(
            select(Dish.chef_id, func.min(Dish.price_paise))
            .where(Dish.chef_id.in_([c.id for c in chefs]), Dish.is_active.is_(True))
            .group_by(Dish.chef_id)
        )
        prices = dict(rows.all())

    return [
        KitchenCardOut(
            **ChefProfileOut.model_validate(c).model_dump(),
            starting_price_paise=prices.get(c.id),
        )
        for c in chefs
    ]


@router.get("/{chef_id}", response_model=KitchenDetailOut)
async def kitchen_detail(chef_id: int, session: AsyncSession = Depends(get_session)):
    chef = await session.get(ChefProfile, chef_id)
    if chef is None or not chef.is_active:
        raise HTTPException(status_code=404, detail="Kitchen not found")
    dishes = list(
        await session.scalars(
            select(Dish)
            .where(Dish.chef_id == chef.id, Dish.is_active.is_(True))
            .order_by(Dish.id)
        )
    )
    return KitchenDetailOut(
        **ChefProfileOut.model_validate(chef).model_dump(),
        dishes=[DishOut.model_validate(d) for d in dishes],
    )
