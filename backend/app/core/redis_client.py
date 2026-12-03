"""
Shared Redis client with a simple circuit breaker.

Redis is an optimization, not a hard dependency. When it fails, `get_client()`
returns None and callers degrade gracefully (cache miss, local rate-limit counter,
direct DB write). The circuit opens for REDIS_RETRY_AFTER_SECONDS so a dead Redis
doesn't add latency to every request.
"""

import logging
import time

import redis

from app.core import config

log = logging.getLogger("redis")

_client = redis.Redis.from_url(
    config.REDIS_URL,
    socket_connect_timeout=0.2,
    socket_timeout=0.2,
    decode_responses=True,
)
_down_until = 0.0


def get_client() -> redis.Redis | None:
    return None if time.monotonic() < _down_until else _client


def mark_down(exc: Exception) -> None:
    global _down_until
    _down_until = time.monotonic() + config.REDIS_RETRY_AFTER_SECONDS
    log.warning("Redis unavailable (%s). Skipping for %ss.", exc.__class__.__name__, config.REDIS_RETRY_AFTER_SECONDS)


def reset() -> None:
    """Reset circuit state (used in tests)."""
    global _down_until
    _down_until = 0.0


def is_up() -> bool:
    client = get_client()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except redis.RedisError as exc:
        mark_down(exc)
        return False
