from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import auth, chefs, deliveries, dishes, orders, slots, wallet
from app.core.config import settings
from app.core.db import get_session
from app.realtime import ws

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="EverythingHealthy API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(chefs.router)
app.include_router(dishes.router)
app.include_router(slots.router)
app.include_router(orders.router)
app.include_router(deliveries.router)
app.include_router(wallet.router)
app.include_router(ws.router)


@app.get("/kitchen", include_in_schema=False)
async def kitchen_screen():
    return FileResponse(STATIC_DIR / "kitchen.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/health/db")
async def health_db(session: AsyncSession = Depends(get_session)):
    await session.execute(text("SELECT 1"))
    return {"database": "connected"}
