from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_role
from app.core.db import get_session
from app.models.chef import ChefProfile
from app.models.user import User
from app.schemas.chef import ChefProfileIn, ChefProfileOut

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


@router.get("", response_model=list[ChefProfileOut])
async def list_chefs(area: str | None = None, session: AsyncSession = Depends(get_session)):
    query = select(ChefProfile).where(ChefProfile.is_active.is_(True))
    if area:
        query = query.where(ChefProfile.area.ilike(area))
    result = await session.scalars(query.order_by(ChefProfile.id))
    return list(result)
