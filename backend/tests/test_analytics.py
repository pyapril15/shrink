from sqlalchemy import func, select

from app.db.models import Click, Url
from app.db.session import SessionLocal
from app.services.analytics import insert_click_batch

IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def test_analytics_records_referrer_device_and_browser(client, make_user, make_link):
    user = make_user()
    link = make_link(user["headers"])
    for _ in range(2):
        client.get(f"/{link['short_code']}", follow_redirects=False,
                   headers={"referer": "https://news.ycombinator.com/item?id=1", "user-agent": IPHONE})

    r = client.get(f"/api/v1/stats/{link['short_code']}/analytics?days=7", headers=user["headers"])
    assert r.status_code == 200
    data = r.json()
    assert data["period_clicks"] == 2 and data["total_clicks"] == 2
    assert len(data["per_day"]) == 7                      # empty days are filled with zeros
    assert data["referrers"][0] == {"label": "news.ycombinator.com", "clicks": 2}
    assert data["devices"][0]["label"] == "Mobile"
    assert data["browsers"][0]["label"] == "Safari"


def test_analytics_days_are_limited(client, make_user, make_link):
    user = make_user()
    link = make_link(user["headers"])
    assert client.get(f"/api/v1/stats/{link['short_code']}/analytics?days=500", headers=user["headers"]).status_code == 422


def test_analytics_are_owner_only(client, make_user, make_link):
    owner, other = make_user(), make_user()
    link = make_link(owner["headers"])
    assert client.get(f"/api/v1/stats/{link['short_code']}/analytics", headers=other["headers"]).status_code == 404


def _url_id(code):
    with SessionLocal() as db:
        return db.scalars(select(Url).where(Url.short_code == code)).one().id


def test_event_processing_is_idempotent(client, make_user, make_link):
    """Queues deliver at-least-once. Processing the same event twice must store it once."""
    user = make_user()
    link = make_link(user["headers"])
    event = {"event_id": "11111111-1111-1111-1111-111111111111", "url_id": _url_id(link["short_code"]),
             "ts": "2026-01-01T10:00:00+00:00", "referrer": "", "user_agent": IPHONE}
    with SessionLocal() as db:
        assert len(insert_click_batch(db, [event, event])) == 1    # duplicate inside one batch
    with SessionLocal() as db:
        assert insert_click_batch(db, [event]) == []
    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(Click).where(Click.event_id == event["event_id"]))
        assert count == 1
        assert db.get(Url, event["url_id"]).click_count == 1


def test_events_for_deleted_links_are_skipped(client):
    event = {"event_id": "22222222-2222-2222-2222-222222222222", "url_id": 99999999, "ts": "", "referrer": "", "user_agent": ""}
    with SessionLocal() as db:
        assert insert_click_batch(db, [event]) == []
