from pydantic import BaseModel, ConfigDict, Field


class RiderIn(BaseModel):
    area: str = Field(min_length=2, max_length=100)


class AvailabilityIn(BaseModel):
    is_available: bool


class RiderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    area: str
    is_available: bool


class DeliveryOut(BaseModel):
    id: int
    order_id: int
    status: str
    rider_id: int | None
    kitchen_name: str
    pickup_address: str | None
    delivery_address: str
    area: str
    total_paise: int
