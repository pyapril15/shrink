"""User operations.

Services use flush() to stage changes without committing. The calling router
owns the transaction, so an action and its audit entry always succeed or fail together.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import User


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalars(select(User).where(User.username == username.lower())).first()


def get_user_by_github_id(db: Session, github_id: str) -> User | None:
    return db.scalars(select(User).where(User.github_id == github_id)).first()


def create_user(
        db: Session,
        username: str,
        password: str | None = None,
        *,
        github_id: str | None = None,
) -> User:
    user = User(
        username=username.lower(),
        password_hash=hash_password(password) if password else None,
        github_id=github_id,
    )
    db.add(user)
    db.flush()
    return user


def set_role(db: Session, user: User, role: str) -> None:
    if role not in ("user", "admin"):
        raise ValueError("role must be 'user' or 'admin'")
    user.role = role
    db.flush()
