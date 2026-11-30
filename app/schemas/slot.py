from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field


class SlotIn(BaseModel):
    slot_date: date
    meal_type: Literal["lunch", "dinner"]
    order_cutoff_at: AwareDatetime  # must include a timezone, e.g. +05:30


class SlotDishIn(BaseModel):
    dish_id: int
    capacity: int = Field(gt=0, le=500)


class SlotDishOut(BaseModel):
    id: int
    dish_id: int
    dish_name: str
    price_paise: int
    capacity: int
    booked: int
    remaining: int


class SlotOut(BaseModel):
    id: int
    chef_id: int
    slot_date: date
    meal_type: str
    order_cutoff_at: AwareDatetime
    dishes: list[SlotDishOut] = []
