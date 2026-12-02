from pydantic import BaseModel, ConfigDict, Field

# Image links must be a site path (/images/...) or an https link.
IMAGE_PATTERN = r"^(/|https://)\S*$"


class DishIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    price_paise: int = Field(gt=0, le=1_000_000)  # 15000 = Rs 150.00
    is_veg: bool = True
    image_url: str | None = Field(default=None, max_length=300, pattern=IMAGE_PATTERN)
    category: str | None = Field(default=None, max_length=40)
    calories: int | None = Field(default=None, ge=0, le=3000)


class DishOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chef_id: int
    name: str
    description: str | None
    price_paise: int
    is_veg: bool
    image_url: str | None
    category: str | None
    calories: int | None
    is_active: bool
