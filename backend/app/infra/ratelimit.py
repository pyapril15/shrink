"""
Fixed-window rate-limit counters stored in Redis.

Fallback to in-process counters if Redis is unavailable — limits still apply
per process. We do NOT fail open: login limits protect passwords.
"""
import math
import threading
import time

import redis

from app.core import redis_client

_lock = threading.Lock()
_local: dict[str, tuple[int, float]] = {}  # key -> (count, window_end)


def _local_hit(key: str, window: int) -> tuple[int, int]:
    now = time.monotonic()
    with _lock:
        if len(_local) > 10_000:
            expired = [k for k, (_, end) in _local.items() if end <= now]
            for k in expired:
                del _local[k]
        count, end = _local.get(key, (0, now + window))
        if now >= end:
            count, end = 0, now + window
        count += 1
        _local[key] = (count, end)
        return count, max(1, math.ceil(end - now))


def _redis_hit(key: str, window: int) -> tuple[int, int] | None:
    client = redis_client.get_client()
    if client is None:
        return None
    try:
        pipe = client.pipeline()
        pipe.incr(key)
        pipe.ttl(key)
        count, ttl = pipe.execute()
        if ttl < 0:
            client.expire(key, window)
            ttl = window
        return count, ttl
    except redis.RedisError as exc:
        redis_client.mark_down(exc)
        return None


def hit(key: str, window: int) -> tuple[int, int]:
    """Increment the counter for `key`. Returns (count so far, seconds until reset)."""
    return _redis_hit(key, window) or _local_hit(key, window)
