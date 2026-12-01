from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AmountIn(BaseModel):
    amount_paise: int = Field(gt=0, le=1_000_000)  # 10000 = Rs 100.00


class TxnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount_paise: int
    kind: str
    order_id: int | None
    created_at: datetime


class WalletOut(BaseModel):
    balance_paise: int
    transactions: list[TxnOut]
