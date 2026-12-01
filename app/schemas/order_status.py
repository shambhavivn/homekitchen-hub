from typing import Literal

from pydantic import BaseModel


class StatusIn(BaseModel):
    status: Literal[
        "accepted", "cooking", "ready", "out_for_delivery", "delivered", "cancelled"
    ]
