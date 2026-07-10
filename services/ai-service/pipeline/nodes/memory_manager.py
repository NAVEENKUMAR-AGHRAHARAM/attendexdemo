"""
Memory Manager Node
Stores conversation turns in Redis.
Key: copilot:session:{employee_id}:{session_id}
TTL: 24 hours, max 20 turns.
"""
import json
import os
from typing import List

import redis.asyncio as redis
import structlog

logger = structlog.get_logger()

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
REDIS_DB_COPILOT = int(os.getenv("REDIS_DB_COPILOT", "2"))
MAX_TURNS = 20
TTL_SECONDS = 86400  # 24 hours

_client = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(
            REDIS_URL, db=REDIS_DB_COPILOT, encoding="utf-8", decode_responses=True
        )
    return _client


async def load_memory(employee_id: str, session_id: str) -> List[dict]:
    """Load conversation history from Redis."""
    key = f"copilot:session:{employee_id}:{session_id}"
    client = get_redis()
    try:
        data = await client.get(key)
        if data:
            return json.loads(data)
    except Exception as e:
        logger.warning("Memory load failed", key=key, error=str(e))
    return []


async def save_to_memory(state: dict) -> dict:
    """
    Node: Memory Manager
    Appends the current turn to Redis conversation history.
    Caps at MAX_TURNS turns.
    """
    employee_id = state["employee_id"]
    session_id = state["session_id"]
    key = f"copilot:session:{employee_id}:{session_id}"

    turn = {
        "query": state.get("query_text") or state.get("transcribed_text", ""),
        "response": state.get("response_text", ""),
        "intent": state.get("intent"),
    }

    history = list(state.get("conversation_history", []))
    history.append(turn)

    # Cap at MAX_TURNS
    if len(history) > MAX_TURNS:
        history = history[-MAX_TURNS:]

    client = get_redis()
    try:
        await client.setex(key, TTL_SECONDS, json.dumps(history))
    except Exception as e:
        logger.warning("Memory save failed", key=key, error=str(e))

    state["conversation_history"] = history
    return state
