from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Click, Url, User
from app.services.shortcode import CODE_OFFSET, encode_base62


def create_short_url(db: Session, original_url: str, user: User) -> Url:
    url = Url(original_url=original_url, user_id=user.id)
    db.add(url)
    db.flush()  # get url.id without committing
    url.short_code = encode_base62(url.id + CODE_OFFSET)
    db.flush()
    return url


def get_by_code(db: Session, code: str) -> Url | None:
    return db.scalars(select(Url).where(Url.short_code == code)).first()


def list_user_urls(db: Session, user: User, limit: int, offset: int) -> list[Url]:
    stmt = (
        select(Url)
        .where(Url.user_id == user.id)
        .order_by(Url.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def delete_link(db: Session, url: Url) -> None:
    db.execute(delete(Click).where(Click.url_id == url.id))
    db.delete(url)
    db.flush()


def set_active(db: Session, url: Url, active: bool) -> None:
    url.is_active = active
    db.flush()
