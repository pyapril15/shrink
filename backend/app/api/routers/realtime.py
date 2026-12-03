"""WebSocket endpoint — live click feed for one link.

Protocol:
  client → {"token": "<JWT>"}     first message, within 5 seconds
  server → {"type": "ready"}      authenticated and subscribed
  server → {"type": "click", ...} one per click as it happens
  server → {"type": "error", ...} then the socket closes

Close codes: 4401 not authenticated, 4404 not your link, 1011 server error.

Events arrive from the worker via Redis Pub/Sub "live:<url_id>". This means any
API replica can hold the socket — it doesn't have to be the one that processed the click.
"""
import asyncio
import logging

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket
from starlette.concurrency import run_in_threadpool

from app.core import config
from app.core.security import decode_access_token
from app.db.models import User
from app.db.session import SessionLocal
from app.services import links

log = logging.getLogger("realtime")
router = APIRouter(prefix="/api/v1/ws", tags=["realtime"])

_AUTH_TIMEOUT = 5  # seconds to send the first message before we close the socket


def _authorize(code: str, user_id: int | None) -> tuple[str, int | None]:
    """Blocking DB work — run in a thread via run_in_threadpool."""
    with SessionLocal() as db:
        user = db.get(User, user_id) if user_id else None
        if user is None:
            return "unauthenticated", None
        url = links.get_by_code(db, code)
        if url is None or url.user_id != user.id:
            return "forbidden", None
        return "ok", url.id


@router.websocket("/links/{code}")
async def live_clicks(ws: WebSocket, code: str):
    await ws.accept()

    try:
        first = await asyncio.wait_for(ws.receive_json(), _AUTH_TIMEOUT)
        token = first.get("token", "") if isinstance(first, dict) else ""
    except Exception:
        await ws.close(code=4401)
        return

    status, url_id = await run_in_threadpool(_authorize, code, decode_access_token(token))
    if status != "ok":
        await ws.close(code=4401 if status == "unauthenticated" else 4404)
        return

    client = aioredis.from_url(config.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
    pubsub = client.pubsub()
    try:
        await pubsub.subscribe(f"live:{url_id}")
    except Exception:
        await ws.send_json({"type": "error", "message": "Live updates temporarily unavailable"})
        await ws.close(code=1011)
        await client.aclose()
        return

    await ws.send_json({"type": "ready"})

    async def forward():
        async for message in pubsub.listen():
            if message["type"] == "message":
                await ws.send_text(message["data"])

    async def watch_disconnect():
        while True:
            if (await ws.receive())["type"] == "websocket.disconnect":
                return

    tasks = [asyncio.create_task(forward()), asyncio.create_task(watch_disconnect())]
    try:
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for t in pending:
            t.cancel()
        for t in done:
            t.exception()
    finally:
        await pubsub.unsubscribe()
        await pubsub.aclose()
        await client.aclose()
