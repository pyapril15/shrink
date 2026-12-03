"""
Redis cache for redirect lookups (cache-aside pattern).

The app must work without Redis. Every function here swallows Redis errors
and returns the same value as a cache miss, so the caller falls back to the DB.
"""
import json

from app.core import config, redis_client
from app.core.redis_client import UpstashRedisError

NOT_FOUND = "not_found"  # sentinel: we know this code doesn't exist
_MISSING_MARKER = "__missing__"


def _key(code: str) -> str:
    return f"url:{code}"


def lookup(code: str):
    """Return entry dict on hit, NOT_FOUND on a negative hit, None on a miss or error."""
    client = redis_client.get_client()
    if client is None:
        return None
    try:
        raw = client.get(_key(code))
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)
        return None
    if raw is None:
        return None
    if raw == _MISSING_MARKER:
        return NOT_FOUND
    return json.loads(raw)


def store(code: str, entry: dict) -> None:
    client = redis_client.get_client()
    if client is None:
        return
    try:
        client.set(_key(code), json.dumps(entry), ex=config.CACHE_TTL_SECONDS)
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)


def store_missing(code: str) -> None:
    """Cache that a code doesn't exist, briefly, to block hammering random codes."""
    client = redis_client.get_client()
    if client is None:
        return
    try:
        client.set(_key(code), _MISSING_MARKER, ex=config.NEGATIVE_TTL_SECONDS)
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)


def forget(code: str) -> None:
    """Invalidate a cache entry immediately (call after create, delete, or disable)."""
    client = redis_client.get_client()
    if client is None:
        return
    try:
        client.delete(_key(code))
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)
