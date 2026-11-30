from pydantic import BaseModel, ConfigDict, Field


class ChefProfileIn(BaseModel):
    kitchen_name: str = Field(min_length=2, max_length=150)
    area: str = Field(min_length=2, max_length=100)
    address: str | None = Field(default=None, max_length=300)


class ChefProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    kitchen_name: str
    area: str
    address: str | None
    rating_avg: float
    is_active: bool
