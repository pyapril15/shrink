"""Audit trail — append-only record of security-relevant actions.

add() stages the row without committing. The caller commits, so the audit entry
is saved in the same transaction as the action it records.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AuditLog, User


def add(
    db: Session,
    action: str,
    *,
    actor: User | None = None,
    target: str | None = None,
    ip: str | None = None,
    detail: str | None = None,
) -> None:
    db.add(AuditLog(
        action=action,
        actor_id=actor.id if actor else None,
        target=target[:64] if target else None,
        ip=ip,
        detail=detail[:255] if detail else None,
    ))


def list_logs(db: Session, limit: int, offset: int, action: str | None = None):
    """Return logs newest-first with the actor username joined."""
    stmt = (
        select(AuditLog, User.username)
        .outerjoin(User, User.id == AuditLog.actor_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if action:
        stmt = stmt.where(AuditLog.action == action)
    return db.execute(stmt).all()
