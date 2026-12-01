import asyncio

import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.db import SessionLocal
from app.core.security import decode_access_token
from app.models.chef import ChefProfile
from app.models.user import User
from app.realtime.pubsub import redis_client

router = APIRouter()


async def user_from_token(token: str) -> User | None:
    try:
        user_id = int(decode_access_token(token)["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
    async with SessionLocal() as session:
        return await session.get(User, user_id)


async def stream(websocket: WebSocket, channel: str) -> None:
    pubsub = redis_client.pubsub()
    await pubsub.subscribe(channel)

    async def forward():
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])

    task = asyncio.create_task(forward())
    try:
        while True:
            await websocket.receive_text()  # raises when the browser disconnects
    except WebSocketDisconnect:
        pass
    finally:
        task.cancel()
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()


@router.websocket("/ws/chef")
async def chef_ws(websocket: WebSocket, token: str):
    await websocket.accept()
    user = await user_from_token(token)
    if user is None or user.role != "chef":
        await websocket.close(code=1008)
        return
    async with SessionLocal() as session:
        profile = await session.scalar(
            select(ChefProfile).where(ChefProfile.user_id == user.id)
        )
    if profile is None:
        await websocket.close(code=1008)
        return
    await stream(websocket, f"chef:{profile.id}")


@router.websocket("/ws/customer")
async def customer_ws(websocket: WebSocket, token: str):
    await websocket.accept()
    user = await user_from_token(token)
    if user is None or user.role != "customer":
        await websocket.close(code=1008)
        return
    await stream(websocket, f"customer:{user.id}")
