"""WebSocket endpoint — live click feed for one link.

Protocol:
  client → {"token": "<JWT>"}     first message, within 5 seconds
  server → {"type": "ready"}      authenticated and subscribed
  server → {"type": "click", ...} one per click as it happens
  server → {"type": "error", ...} then the socket closes

Close codes: 4401 not authenticated, 4404 not your link, 1011 server error.

The WebSocket polls persisted SQLite clicks because Upstash REST has no Pub/Sub
subscriber. Clicks queued through Upstash appear after the worker persists them.
"""
import asyncio

from fastapi import APIRouter, WebSocket
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.core.security import decode_access_token
from app.db.models import Click, User
from app.db.session import SessionLocal
from app.services import links

router = APIRouter(prefix="/api/v1/ws", tags=["realtime"])

_AUTH_TIMEOUT = 5  # seconds to send the first message before we close the socket
_POLL_INTERVAL = 0.5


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


def _latest_click_id(url_id: int) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.max(Click.id)).where(Click.url_id == url_id)) or 0


def _clicks_after(url_id: int, last_id: int) -> list[dict]:
    with SessionLocal() as db:
        rows = db.scalars(
            select(Click)
            .where(Click.url_id == url_id, Click.id > last_id)
            .order_by(Click.id)
            .limit(100)
        ).all()
        return [
            {
                "id": click.id,
                "type": "click",
                "url_id": click.url_id,
                "ts": click.clicked_at.isoformat(),
                "referrer": click.referrer,
                "device": click.device,
                "browser": click.browser,
            }
            for click in rows
        ]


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

    last_id = await run_in_threadpool(_latest_click_id, url_id)
    await ws.send_json({"type": "ready"})

    while True:
        try:
            message = await asyncio.wait_for(ws.receive(), timeout=_POLL_INTERVAL)
        except asyncio.TimeoutError:
            message = None

        if message and message["type"] == "websocket.disconnect":
            return

        clicks = await run_in_threadpool(_clicks_after, url_id, last_id)
        for click in clicks:
            last_id = click["id"]
            click.pop("id")
            await ws.send_json(click)
