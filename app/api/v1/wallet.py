from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.core.db import get_session
from app.models.user import User
from app.models.wallet import Wallet, WalletTransaction
from app.schemas.wallet import AmountIn, TxnOut, WalletOut
from app.services.wallet import ensure_wallet, top_up, withdraw

router = APIRouter(prefix="/api/v1/wallet", tags=["wallet"])


async def wallet_out(session: AsyncSession, user_id: int) -> WalletOut:
    wallet = await ensure_wallet(session, user_id)
    await session.commit()
    balance = await session.scalar(
        select(Wallet.balance_paise).where(Wallet.id == wallet.id)
    )
    txns = await session.scalars(
        select(WalletTransaction)
        .where(WalletTransaction.wallet_id == wallet.id)
        .order_by(WalletTransaction.id.desc())
        .limit(20)
    )
    return WalletOut(
        balance_paise=balance,
        transactions=[TxnOut.model_validate(t) for t in txns],
    )


@router.get("", response_model=WalletOut)
async def my_wallet(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    return await wallet_out(session, user.id)


@router.post("/topup", response_model=WalletOut)
async def topup(
    data: AmountIn,
    user: User = Depends(require_role("customer")),
    session: AsyncSession = Depends(get_session),
):
    # Simulated payment. A real gateway (e.g. Razorpay test mode) would plug in here.
    await top_up(session, user.id, data.amount_paise)
    await session.commit()
    return await wallet_out(session, user.id)


@router.post("/withdraw", response_model=WalletOut)
async def withdraw_earnings(
    data: AmountIn,
    user: User = Depends(require_role("chef")),
    session: AsyncSession = Depends(get_session),
):
    if not await withdraw(session, user.id, data.amount_paise):
        await session.rollback()
        raise HTTPException(status_code=402, detail="Insufficient balance")
    await session.commit()
    return await wallet_out(session, user.id)
