from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint("balance_paise >= 0", name="ck_wallets_balance_nonnegative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # "user:5", or "escrow" / "platform" for system wallets
    owner_key: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    balance_paise: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class WalletTransaction(Base):
    """Append-only ledger. Amounts are signed: money in is +, money out is -."""

    __tablename__ = "wallet_transactions"
    __table_args__ = (
        UniqueConstraint(
            "order_id", "kind", "wallet_id", name="uq_wallet_txn_order_kind_wallet"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    amount_paise: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(20))  # topup, payment, refund, settlement, withdrawal
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
