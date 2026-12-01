import json

import redis.asyncio as aioredis

from app.core.config import settings

redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)


async def publish(channel: str, payload: dict) -> None:
    try:
        await redis_client.publish(channel, json.dumps(payload, default=str))
    except Exception:
        pass  # live updates are best-effort and must never break an order
