"""Click worker — consumes the Upstash Redis Stream and writes events to SQLite.

Run with:  python -m app.worker

Reliability:
  - Consumer group + XACK: an event is only removed after it's safely stored.
  - Pending reclaim: events a crashed worker held are retried after WORKER_RECLAIM_IDLE_MS.
  - Dead-letter stream: after WORKER_MAX_DELIVERIES failures the event moves to
    "clicks:dead" so one bad event can't block the queue indefinitely.
  - Idempotent inserts: reprocessing the same event is harmless (see analytics.insert_click_batch).
"""

import logging
import os
import signal
import socket
import threading

from prometheus_client import start_http_server

from app.core import config, metrics
from app.core.logging import setup_logging
from app.core.redis_client import UpstashRedisClient, UpstashRedisError, get_client
from app.db.session import SessionLocal
from app.infra import events
from app.services import analytics

log = logging.getLogger("worker")


def _next_batch(client: UpstashRedisClient, consumer: str) -> list[tuple[str, dict[str, str]]]:
    # 1. Reclaim events another (crashed) worker left pending past the idle threshold.
    reply = client.xautoclaim(
        config.CLICK_STREAM, config.CLICK_GROUP, consumer,
        min_idle_time=config.WORKER_RECLAIM_IDLE_MS,
        start_id="0-0",
        count=config.WORKER_BATCH_SIZE,
    )
    claimed = [(mid, fields) for mid, fields in reply[1] if fields]
    if claimed:
        return claimed
    # 2. Poll for new events. The REST API does not support blocking reads.
    response = client.xreadgroup(
        config.CLICK_GROUP, consumer,
        {config.CLICK_STREAM: ">"},
        count=config.WORKER_BATCH_SIZE,
    )
    return response[0][1] if response else []


def _dead_letter(
    client: UpstashRedisClient,
    batch: list[tuple[str, dict[str, str]]],
) -> None:
    """Move events that have failed too many times to the dead-letter stream."""
    for message_id, fields in batch:
        info = client.xpending(
            config.CLICK_STREAM, config.CLICK_GROUP,
            start=message_id, end=message_id, count=1,
        )
        deliveries = int(info[0][3]) if info else 1
        if deliveries >= config.WORKER_MAX_DELIVERIES:
            client.xadd(
                config.CLICK_DEAD_STREAM,
                {**fields, "original_id": message_id},
                maxlen=10_000, approximate=True,
            )
            client.xack(config.CLICK_STREAM, config.CLICK_GROUP, message_id)
            metrics.WORKER_EVENTS.labels("dead_lettered").inc()
            log.error("Event %s dead-lettered after %d attempts", message_id, deliveries)
        else:
            metrics.WORKER_EVENTS.labels("retry").inc()


def _process(
    client: UpstashRedisClient,
    batch: list[tuple[str, dict[str, str]]],
) -> None:
    ids = [mid for mid, _ in batch]
    try:
        with SessionLocal() as db:
            inserted = analytics.insert_click_batch(db, [fields for _, fields in batch])
    except Exception:
        log.exception("Failed to store %d events", len(batch))
        _dead_letter(client, batch)
        return

    client.xack(config.CLICK_STREAM, config.CLICK_GROUP, *ids)
    metrics.WORKER_EVENTS.labels("processed").inc(len(inserted))
    metrics.WORKER_EVENTS.labels("duplicate").inc(len(batch) - len(inserted))

    log.info("Stored %d events (%d duplicates/stale)", len(inserted), len(batch) - len(inserted))


def run() -> None:
    setup_logging()
    start_http_server(config.WORKER_METRICS_PORT)
    consumer = f"{socket.gethostname()}-{os.getpid()}"
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())

    client = get_client()
    if client is None:
        log.warning("Upstash Redis is not configured; click events are written directly by the API")
        return
    log.info("Worker %s started (stream=%s group=%s)", consumer, config.CLICK_STREAM, config.CLICK_GROUP)

    group_ready = False
    while not stop.is_set():
        try:
            if not group_ready:
                events.ensure_group(client)
                group_ready = True
            batch = _next_batch(client, consumer)
            if batch:
                _process(client, batch)
            else:
                stop.wait(config.WORKER_POLL_INTERVAL_SECONDS)
        except UpstashRedisError as exc:
            group_ready = False
            log.warning("Upstash Redis error (%s), retrying in 2s", exc.__class__.__name__)
            stop.wait(2)
        except Exception:
            log.exception("Unexpected worker error")
            stop.wait(1)

    log.info("Worker %s stopped", consumer)
