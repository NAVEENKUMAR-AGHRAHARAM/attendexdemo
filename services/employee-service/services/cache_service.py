"""Redis cache service with JSON serialization."""
import json
import os
from typing import Any, Optional

import redis.asyncio as redis
import structlog

logger = structlog.get_logger()

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
REDIS_DB_CACHE = int(os.getenv("REDIS_DB_CACHE", "0"))

_client: Optional[redis.Redis] = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(
            REDIS_URL, db=REDIS_DB_CACHE, encoding="utf-8", decode_responses=True
        )
    return _client


class CacheService:
    def __init__(self):
        self.client = get_redis()

    async def get(self, key: str) -> Optional[Any]:
        try:
            value = await self.client.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
        return None

    async def set(self, key: str, value: Any, ttl: int = 300) -> None:
        try:
            await self.client.setex(key, ttl, json.dumps(value, default=str))
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))

    async def delete(self, key: str) -> None:
        try:
            await self.client.delete(key)
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))

    async def delete_pattern(self, pattern: str) -> None:
        try:
            keys = await self.client.keys(pattern)
            if keys:
                await self.client.delete(*keys)
        except Exception as e:
            logger.warning("Cache delete pattern failed", pattern=pattern, error=str(e))
