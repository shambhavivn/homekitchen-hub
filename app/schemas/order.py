from datetime import datetime

from pydantic import BaseModel, Field


class OrderItemIn(BaseModel):
    slot_dish_id: int
    qty: int = Field(ge=1, le=20)


class OrderIn(BaseModel):
    slot_id: int
    delivery_address: str = Field(min_length=5, max_length=300)
    items: list[OrderItemIn] = Field(min_length=1, max_length=10)


class OrderItemOut(BaseModel):
    slot_dish_id: int
    dish_name: str
    qty: int
    unit_price_paise: int


class OrderOut(BaseModel):
    id: int
    customer_id: int
    chef_id: int
    slot_id: int
    status: str
    total_paise: int
    delivery_address: str
    created_at: datetime
    items: list[OrderItemOut]
