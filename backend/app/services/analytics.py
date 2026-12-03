"""Click recording and analytics queries.

Write path:
  redirect → record_click() → Redis stream → worker → insert_click_batch() → DB
                                     ↓ Redis down
                              insert_click_batch() directly
"""
import logging
import uuid
from collections import Counter
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import metrics
from app.db.models import Click, Url
from app.db.session import SessionLocal
from app.infra import events
from app.services.useragent import parse_browser, parse_device, parse_referrer

log = logging.getLogger("analytics")


def _parse_ts(value: str | None) -> datetime:
    """Parse an ISO timestamp from an event into a naive UTC datetime."""
    try:
        parsed = datetime.fromisoformat(value) if value else datetime.now(timezone.utc)
    except ValueError:
        parsed = datetime.now(timezone.utc)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def insert_click_batch(db: Session, batch: list[dict]) -> list[dict]:
    """Write click events to the database. Idempotent — safe to call with the same events twice.

    - Duplicates (same event_id) are skipped.
    - Events for deleted links are silently dropped.
    - click_count is incremented atomically in SQL.

    Returns the events that were actually inserted (the worker broadcasts these live).
    """
    valid = [e for e in batch if e.get("event_id") and str(e.get("url_id", "")).isdigit()]
    if not valid:
        return []

    for attempt in (1, 2):
        try:
            event_ids = [e["event_id"] for e in valid]
            url_ids = {int(e["url_id"]) for e in valid}

            seen_ids: set[str] = {
                row[0]
                for row in db.execute(
                    select(Click.event_id).where(Click.event_id.in_(event_ids))
                )
            }
            live_url_ids: set[int] = {
                row[0]
                for row in db.execute(
                    select(Url.id).where(Url.id.in_(url_ids))
                )
            }

            inserted: list[dict] = []
            per_url: Counter = Counter()

            for e in valid:
                url_id = int(e["url_id"])
                if e["event_id"] in seen_ids or url_id not in live_url_ids:
                    continue
                seen_ids.add(e["event_id"])
                click = Click(
                    url_id=url_id,
                    event_id=e["event_id"],
                    clicked_at=_parse_ts(e.get("ts")),
                    referrer=parse_referrer(e.get("referrer")),
                    device=parse_device(e.get("user_agent")),
                    browser=parse_browser(e.get("user_agent")),
                )
                db.add(click)
                per_url[url_id] += 1
                inserted.append({
                    "url_id": url_id,
                    "ts": click.clicked_at.isoformat(),
                    "referrer": click.referrer,
                    "device": click.device,
                    "browser": click.browser,
                })

            for url_id, n in per_url.items():
                db.execute(
                    update(Url).where(Url.id == url_id).values(click_count=Url.click_count + n)
                )

            db.commit()
            return inserted

        except IntegrityError:
            # Another worker inserted one of these event_ids concurrently.
            # Retry once — the duplicate check will now exclude it.
            db.rollback()
            if attempt == 2:
                raise

    return []


def record_click(
    url_id: int,
    referer: str | None,
    user_agent: str | None,
    request_id: str = "-",
) -> None:
    """Called as a background task after the redirect response is sent.

    Publishes to the Redis stream when possible; falls back to a direct DB write if Redis
    is unavailable. Must never raise.
    """
    event = {
        "event_id": str(uuid.uuid4()),
        "url_id": url_id,
        "ts": datetime.now(timezone.utc).isoformat(),
        "referrer": (referer or "")[:512],
        "user_agent": (user_agent or "")[:512],
        "request_id": request_id,
    }
    try:
        if events.publish_click(event):
            metrics.CLICK_EVENTS.labels("queued").inc()
            return
        metrics.CLICK_EVENTS.labels("direct").inc()
        with SessionLocal() as db:
            inserted = insert_click_batch(db, [event])
        for item in inserted:
            events.publish_live(item["url_id"], {"type": "click", **item})
    except Exception:
        log.exception("Failed to record click for url_id=%s", url_id)


def _top(db: Session, column, url_id: int, since: datetime, limit: int = 5) -> list[dict]:
    stmt = (
        select(column, func.count().label("n"))
        .where(Click.url_id == url_id, Click.clicked_at >= since)
        .group_by(column)
        .order_by(func.count().desc())
        .limit(limit)
    )
    return [{"label": label, "clicks": n} for label, n in db.execute(stmt)]


def get_analytics(db: Session, url: Url, days: int) -> dict:
    """Aggregate click stats. `db` can be a read-replica session."""
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    since = datetime.combine(start, time.min)

    day_col = func.date(Click.clicked_at)
    rows = db.execute(
        select(day_col, func.count())
        .where(Click.url_id == url.id, Click.clicked_at >= since)
        .group_by(day_col)
    ).all()
    counts = {str(d): n for d, n in rows}

    per_day = [
        {
            "date": str(start + timedelta(days=i)),
            "clicks": counts.get(str(start + timedelta(days=i)), 0),
        }
        for i in range(days)
    ]

    return {
        "total_clicks": url.click_count,
        "period_clicks": sum(p["clicks"] for p in per_day),
        "period_days": days,
        "per_day": per_day,
        "referrers": _top(db, Click.referrer, url.id, since),
        "devices": _top(db, Click.device, url.id, since),
        "browsers": _top(db, Click.browser, url.id, since),
    }
