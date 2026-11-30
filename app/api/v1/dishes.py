from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.dish import Dish
from app.models.user import User
from app.schemas.dish import DishIn, DishOut

router = APIRouter(prefix="/api/v1/dishes", tags=["dishes"])


async def get_my_chef_profile(
    user: User = Depends(require_role("chef")),
    session: AsyncSession = Depends(get_session),
) -> ChefProfile:
    profile = await session.scalar(
        select(ChefProfile).where(ChefProfile.user_id == user.id)
    )
    if profile is None:
        raise HTTPException(status_code=400, detail="Create your chef profile first")
    return profile


@router.post("", response_model=DishOut, status_code=status.HTTP_201_CREATED)
async def create_dish(
    data: DishIn,
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    dish = Dish(chef_id=chef.id, **data.model_dump())
    session.add(dish)
    await session.commit()
    await session.refresh(dish)
    return dish


@router.get("/mine", response_model=list[DishOut])
async def my_dishes(
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    result = await session.scalars(
        select(Dish).where(Dish.chef_id == chef.id).order_by(Dish.id)
    )
    return list(result)


@router.get("", response_model=list[DishOut])
async def list_dishes(
    chef_id: int | None = None,
    is_veg: bool | None = None,
    max_price_paise: int | None = None,
    session: AsyncSession = Depends(get_session),
):
    query = select(Dish).where(Dish.is_active.is_(True))
    if chef_id is not None:
        query = query.where(Dish.chef_id == chef_id)
    if is_veg is not None:
        query = query.where(Dish.is_veg.is_(is_veg))
    if max_price_paise is not None:
        query = query.where(Dish.price_paise <= max_price_paise)
    result = await session.scalars(query.order_by(Dish.id))
    return list(result)


@router.delete("/{dish_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_dish(
    dish_id: int,
    chef: ChefProfile = Depends(get_my_chef_profile),
    session: AsyncSession = Depends(get_session),
):
    dish = await session.get(Dish, dish_id)
    if dish is None or dish.chef_id != chef.id:
        raise HTTPException(status_code=404, detail="Dish not found")
    dish.is_active = False  # soft delete, so old orders keep their history
    await session.commit()
