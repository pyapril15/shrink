"""Admin endpoints — requires role "admin" on every handler."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.api.deps import require_role
from app.api.limits import client_ip
from app.api.routers.links import _to_response
from app.api.schemas import AdminUserResponse, AuditLogResponse, UrlResponse
from app.db.models import Url, User
from app.db.session import get_db
from app.infra import cache
from app.services import audit, links

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    stmt = (
        select(User, func.count(Url.id).label("link_count"))
        .outerjoin(Url, Url.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
        .limit(limit)
        .offset(offset)
    )
    rows = db.execute(stmt).all()
    return [
        AdminUserResponse(
            id=u.id, username=u.username, role=u.role,
            link_count=link_count, created_at=u.created_at,
        )
        for u, link_count in rows
    ]


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    action: str | None = Query(None, max_length=40),
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return [
        AuditLogResponse(
            id=log.id, created_at=log.created_at, actor=username,
            action=log.action, target=log.target, ip=log.ip, detail=log.detail,
        )
        for log, username in audit.list_logs(db, limit, offset, action)
    ]


def _set_active(code: str, active: bool, request: Request, admin: User, db: Session) -> UrlResponse:
    url = links.get_by_code(db, code)
    if not url:
        raise HTTPException(404, "Short link not found")
    links.set_active(db, url, active)
    action = "link.enable" if active else "link.disable"
    audit.add(db, action, actor=admin, target=code, ip=client_ip(request))
    db.commit()
    cache.forget(code)
    return _to_response(url)


@router.post("/links/{code}/disable", response_model=UrlResponse)
def disable_link(
    code: str,
    request: Request,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return _set_active(code, False, request, admin, db)


@router.post("/links/{code}/enable", response_model=UrlResponse)
def enable_link(
    code: str,
    request: Request,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    return _set_active(code, True, request, admin, db)
