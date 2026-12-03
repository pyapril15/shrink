from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import (
    DATABASE_MAX_OVERFLOW,
    DATABASE_POOL_SIZE,
    DATABASE_URL,
    READ_DATABASE_URL,
)


def _make_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(
        url,
        pool_pre_ping=True,  # test connections before use — survives DB restarts
        pool_size=DATABASE_POOL_SIZE,
        max_overflow=DATABASE_MAX_OVERFLOW,
    )


engine = _make_engine(DATABASE_URL)
read_engine = engine if READ_DATABASE_URL == DATABASE_URL else _make_engine(READ_DATABASE_URL)

SessionLocal = sessionmaker(bind=engine, autoflush=False)
ReadSessionLocal = sessionmaker(bind=read_engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_read_db():
    """Session for read-only queries — may point at a read replica."""
    db = ReadSessionLocal()
    try:
        yield db
    finally:
        db.close()
