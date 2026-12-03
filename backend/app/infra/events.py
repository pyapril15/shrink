"""Publish click events to the Upstash stream for asynchronous persistence."""

from app.core import config, redis_client
from app.core.redis_client import UpstashRedisClient, UpstashRedisError


def publish_click(event: dict) -> bool:
    """Append a click event to the stream; return False when Redis is unavailable."""
    client = redis_client.get_client()
    if client is None:
        return False
    try:
        fields = {k: "" if v is None else str(v) for k, v in event.items()}
        client.xadd(config.CLICK_STREAM, fields, maxlen=config.STREAM_MAXLEN)
        return True
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)
        return False


def stream_length() -> int | None:
    """Current backlog size (None if Redis is unavailable)."""
    client = redis_client.get_client()
    if client is None:
        return None
    try:
        return int(client.xlen(config.CLICK_STREAM))
    except UpstashRedisError as exc:
        redis_client.mark_down(exc)
        return None


def ensure_group(client: UpstashRedisClient) -> None:
    """Create the consumer group and stream if they don't exist yet.

    id="0" means a new group also processes events that existed before it was created.
    """
    try:
        client.xgroup_create(config.CLICK_STREAM, config.CLICK_GROUP, id="0", mkstream=True)
    except UpstashRedisError as exc:
        if "BUSYGROUP" not in str(exc):
            raise
