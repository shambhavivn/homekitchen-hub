from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chef import ChefProfile
from app.models.order import Order
from app.models.wallet import Wallet, WalletTransaction

COMMISSION_PERCENT = 10


async def _ensure(session: AsyncSession, owner_key: str, user_id: int | None = None) -> Wallet:
    # Safe even if two requests create the same wallet at the same moment.
    await session.execute(
        insert(Wallet)
        .values(owner_key=owner_key, user_id=user_id, balance_paise=0)
        .on_conflict_do_nothing(index_elements=["owner_key"])
    )
    return await session.scalar(select(Wallet).where(Wallet.owner_key == owner_key))


async def ensure_wallet(session: AsyncSession, user_id: int) -> Wallet:
    return await _ensure(session, f"user:{user_id}", user_id)


async def _move(
    session: AsyncSession,
    kind: str,
    legs: list[tuple[int, int]],
    order_id: int | None = None,
) -> bool:
    """Apply balance changes atomically. Each leg is (wallet_id, signed amount).
    A leg fails if it would push that wallet below zero. If this returns False,
    the caller must roll back the transaction."""
    for wallet_id, delta in sorted(legs):
        result = await session.execute(
            update(Wallet)
            .where(Wallet.id == wallet_id, Wallet.balance_paise + delta >= 0)
            .values(balance_paise=Wallet.balance_paise + delta)
            .returning(Wallet.id)
            .execution_options(synchronize_session=False)
        )
        if result.first() is None:
            return False
        session.add(
            WalletTransaction(
                wallet_id=wallet_id, amount_paise=delta, kind=kind, order_id=order_id
            )
        )
    return True


async def top_up(session: AsyncSession, user_id: int, amount: int) -> bool:
    wallet = await ensure_wallet(session, user_id)
    return await _move(session, "topup", [(wallet.id, amount)])


async def withdraw(session: AsyncSession, user_id: int, amount: int) -> bool:
    wallet = await ensure_wallet(session, user_id)
    return await _move(session, "withdrawal", [(wallet.id, -amount)])


async def pay_for_order(
    session: AsyncSession, customer_id: int, order_id: int, amount: int
) -> bool:
    customer = await ensure_wallet(session, customer_id)
    escrow = await _ensure(session, "escrow")
    return await _move(
        session, "payment", [(customer.id, -amount), (escrow.id, amount)], order_id
    )


async def _paid_amount(session: AsyncSession, order_id: int) -> int | None:
    paid = await session.scalar(
        select(WalletTransaction.amount_paise).where(
            WalletTransaction.order_id == order_id,
            WalletTransaction.kind == "payment",
            WalletTransaction.amount_paise < 0,
        )
    )
    return -paid if paid is not None else None


async def refund_order(session: AsyncSession, order: Order) -> None:
    amount = await _paid_amount(session, order.id)
    if amount is None:
        return  # old order from before wallets existed, nothing was paid
    customer = await ensure_wallet(session, order.customer_id)
    escrow = await _ensure(session, "escrow")
    ok = await _move(
        session, "refund", [(escrow.id, -amount), (customer.id, amount)], order.id
    )
    if not ok:
        raise RuntimeError("Ledger inconsistency while refunding")


async def settle_order(session: AsyncSession, order: Order) -> None:
    amount = await _paid_amount(session, order.id)
    if amount is None:
        return
    chef = await session.get(ChefProfile, order.chef_id)
    chef_wallet = await ensure_wallet(session, chef.user_id)
    escrow = await _ensure(session, "escrow")
    platform = await _ensure(session, "platform")

    commission = amount * COMMISSION_PERCENT // 100
    earning = amount - commission
    legs = [(escrow.id, -amount), (chef_wallet.id, earning)]
    if commission > 0:
        legs.append((platform.id, commission))
    if not await _move(session, "settlement", legs, order.id):
        raise RuntimeError("Ledger inconsistency while settling")
