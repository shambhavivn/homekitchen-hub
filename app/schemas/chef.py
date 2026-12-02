from pydantic import BaseModel, ConfigDict, Field

from app.schemas.dish import IMAGE_PATTERN, DishOut


class ChefProfileIn(BaseModel):
    kitchen_name: str = Field(min_length=2, max_length=150)
    area: str = Field(min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=300)
    cuisine: str | None = Field(default=None, max_length=60)
    description: str | None = Field(default=None, max_length=400)
    cover_image: str | None = Field(default=None, max_length=300, pattern=IMAGE_PATTERN)
    prep_minutes: int | None = Field(default=None, ge=5, le=180)


class ChefProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    kitchen_name: str
    area: str
    address: str | None
    cuisine: str | None
    description: str | None
    cover_image: str | None
    prep_minutes: int | None
    rating_avg: float
    is_active: bool


class KitchenCardOut(ChefProfileOut):
    starting_price_paise: int | None = None


class KitchenDetailOut(ChefProfileOut):
    dishes: list[DishOut]
