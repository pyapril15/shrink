from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.limits import client_ip, rate_limit_user
from app.api.schemas import AnalyticsResponse, ShortenRequest, UrlResponse
from app.core import config
from app.db.models import User
from app.db.session import get_db, get_read_db
from app.infra import cache
from app.services import analytics, audit, links

router = APIRouter(prefix="/api/v1", tags=["links"])


def _to_response(url) -> UrlResponse:
    return UrlResponse(
        short_code=url.short_code,
        short_url=f"{config.BASE_URL}/{url.short_code}",
        original_url=url.original_url,
        click_count=url.click_count,
        is_active=url.is_active,
        created_at=url.created_at,
    )


def _get_owned(code: str, user: User, db: Session):
    """Return the URL only if the caller owns it.

    Returns 404 for both 'not found' and 'not yours' — avoids confirming that
    a code exists to someone who doesn't own it.
    """
    url = links.get_by_code(db, code)
    if not url or url.user_id != user.id:
        raise HTTPException(404, "Short link not found")
    return url


@router.post("/shorten", response_model=UrlResponse, status_code=201,
             dependencies=[Depends(rate_limit_user("shorten", *config.SHORTEN_LIMIT))])
def shorten(
    body: ShortenRequest,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    url = links.create_short_url(db, str(body.url), user)
    audit.add(db, "link.create", actor=user, target=url.short_code, ip=client_ip(request))
    db.commit()
    # A negative-cache entry for this code (from an earlier 404 hit) would cause
    # the new link to 404 until it expires. Clear it immediately.
    cache.forget(url.short_code)
    return _to_response(url)


@router.get("/links", response_model=list[UrlResponse])
def my_links(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [_to_response(u) for u in links.list_user_urls(db, user, limit, offset)]


@router.get("/stats/{code}", response_model=UrlResponse)
def stats(code: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _to_response(_get_owned(code, user, db))


@router.get("/stats/{code}/analytics", response_model=AnalyticsResponse)
def link_analytics(
    code: str,
    days: int = Query(30, ge=1, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    read_db: Session = Depends(get_read_db),
):
    # Ownership check runs on the primary — a just-created link may not be on the replica yet.
    url = _get_owned(code, user, db)
    return analytics.get_analytics(read_db, url, days)


@router.delete("/links/{code}", status_code=204)
def delete_link(
    code: str,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    url = _get_owned(code, user, db)
    links.delete_link(db, url)
    audit.add(db, "link.delete", actor=user, target=code, ip=client_ip(request))
    db.commit()
    cache.forget(code)
