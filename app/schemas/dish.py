from pydantic import BaseModel, ConfigDict, Field


class DishIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    price_paise: int = Field(gt=0, le=1_000_000)  # 15000 = Rs 150.00
    is_veg: bool = True


class DishOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chef_id: int
    name: str
    description: str | None
    price_paise: int
    is_veg: bool
    is_active: bool
