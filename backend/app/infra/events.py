"""
Event publishing (producer side).

Two channels:
  Redis Stream  "clicks:stream"  — durable queue; the worker consumes it and writes to the DB.
                                   At-least-once delivery via consumer groups + ack.
  Redis Pub/Sub "live:<url_id>"  — fire-and-forget; WebSocket handlers subscribe to push
                                   real-time clicks to open browser tabs.
"""
import json
import logging

import redis

from app.core import config, redis_client

log = logging.getLogger("events")


def publish_click(event: dict) -> bool:
    """Append a click event to the stream. Returns False if Redis is unavailable."""
    client = redis_client.get_client()
    if client is None:
        return False
    try:
        fields = {k: "" if v is None else str(v) for k, v in event.items()}
        client.xadd(config.CLICK_STREAM, fields, maxlen=config.STREAM_MAXLEN, approximate=True)
        return True
    except redis.RedisError as exc:
        redis_client.mark_down(exc)
        return False


def publish_live(url_id: int, payload: dict) -> None:
    """Best-effort real-time notification to open WebSocket connections."""
    client = redis_client.get_client()
    if client is None:
        return
    try:
        client.publish(f"live:{url_id}", json.dumps(payload))
    except redis.RedisError as exc:
        redis_client.mark_down(exc)


def stream_length() -> int | None:
    """Current backlog size (None if Redis is unavailable)."""
    client = redis_client.get_client()
    if client is None:
        return None
    try:
        return int(client.xlen(config.CLICK_STREAM))
    except redis.RedisError as exc:
        redis_client.mark_down(exc)
        return None


def ensure_group(client: redis.Redis) -> None:
    """Create the consumer group and stream if they don't exist yet.

    id="0" means a new group also processes events that existed before it was created.
    """
    try:
        client.xgroup_create(config.CLICK_STREAM, config.CLICK_GROUP, id="0", mkstream=True)
    except redis.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise
