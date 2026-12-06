import json
import logging
import time
from typing import Any
import redis
from redis.exceptions import RedisError
from fastapi import HTTPException, Request, status
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

redis_client = redis.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


def summary_cache_key(user_id: int) -> str:
    return f"summary:user:{user_id}"


def get_cached_json(key: str) -> Any | None:
    try:
        raw_value = redis_client.get(key)
        if raw_value is None:
            return None
        return json.loads(raw_value)
    except RedisError as exc:
        logger.warning("Redis GET failed for key %s: %s", key, exc)
        return None


def set_cached_json(key: str, value: Any, ttl_seconds: int) -> None:
    try:
        serialized = json.dumps(value, default=str)
        redis_client.setex(key, ttl_seconds, serialized)
    except RedisError as exc:
        logger.warning("Redis SETEX failed for key %s: %s", key, exc)


def invalidate_cache(key: str) -> None:
    try:
        redis_client.delete(key)
    except RedisError as exc:
        logger.warning("Redis DELETE failed for key %s: %s", key, exc)


def rate_limiter(scope: str, max_requests: int, window_seconds: int):
    """FastAPI dependency enforcing a fixed-window rate limit per client IP."""

    def _dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        window_bucket = int(time.time() // window_seconds)
        key = f"ratelimit:{scope}:{client_ip}:{window_bucket}"

        try:
            current_count = redis_client.incr(key)
            if current_count == 1:
                redis_client.expire(key, window_seconds)

            if current_count > max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded ({max_requests} requests per {window_seconds}s). Try again shortly.",
                    headers={"Retry-After": str(window_seconds)},
                )
        except RedisError as exc:
            # Fail open if Redis is temporarily unavailable so legitimate users aren't blocked
            logger.warning("Redis rate limiter skipped due to connection error: %s", exc)

    return _dependency