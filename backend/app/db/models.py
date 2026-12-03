"""Database tables. Keep in sync with migrations/ (CI runs `alembic check`)."""
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))  # null for OAuth-only users
    role: Mapped[str] = mapped_column(String(10), default="user", server_default="user")
    github_id: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    urls: Mapped[list["Url"]] = relationship(back_populates="owner")


class Url(Base):
    __tablename__ = "urls"

    id: Mapped[int] = mapped_column(primary_key=True)
    short_code: Mapped[str | None] = mapped_column(String(10), unique=True, index=True)
    original_url: Mapped[str] = mapped_column(String(2048))
    click_count: Mapped[int] = mapped_column(Integer, default=0)  # denormalized for fast listing
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=sa.true())
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    owner: Mapped["User"] = relationship(back_populates="urls")


class Click(Base):
    """One row per redirect. All analytics are computed from this table."""
    __tablename__ = "clicks"
    # Every analytics query filters on (url_id, clicked_at).
    __table_args__ = (Index("ix_clicks_url_time", "url_id", "clicked_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    url_id: Mapped[int] = mapped_column(ForeignKey("urls.id"))
    clicked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    referrer: Mapped[str] = mapped_column(String(100))
    device: Mapped[str] = mapped_column(String(10))
    browser: Mapped[str] = mapped_column(String(10))
    # Unique per event. The worker uses this to make inserts idempotent: processing the
    # same event twice (at-least-once delivery) stores it once.
    event_id: Mapped[str | None] = mapped_column(String(36), unique=True, index=True)


class AuditLog(Base):
    """Append-only log of security-relevant actions."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(40), index=True)
    target: Mapped[str | None] = mapped_column(String(64))
    ip: Mapped[str | None] = mapped_column(String(45))
    detail: Mapped[str | None] = mapped_column(String(255))
