from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Slot(Base):
    __tablename__ = "slots"
    __table_args__ = (
        UniqueConstraint("chef_id", "slot_date", "meal_type", name="uq_slot_chef_date_meal"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    chef_id: Mapped[int] = mapped_column(ForeignKey("chef_profiles.id"), index=True)
    slot_date: Mapped[date] = mapped_column(Date, index=True)
    meal_type: Mapped[str] = mapped_column(String(20))  # lunch or dinner
    order_cutoff_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SlotDish(Base):
    __tablename__ = "slot_dishes"
    __table_args__ = (
        UniqueConstraint("slot_id", "dish_id", name="uq_slot_dish"),
        CheckConstraint("capacity > 0", name="ck_slot_dishes_capacity_positive"),
        CheckConstraint("booked >= 0", name="ck_slot_dishes_booked_nonnegative"),
        CheckConstraint("booked <= capacity", name="ck_slot_dishes_booked_within_capacity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("slots.id"), index=True)
    dish_id: Mapped[int] = mapped_column(ForeignKey("dishes.id"))
    capacity: Mapped[int] = mapped_column(Integer)
    booked: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
