"""
Database Configuration

1. Create database engines.
2. Create database sessions.
3. Provide FastAPI dependencies.
4. Define a common Base class for models.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.core.config import DATABASE_URL, READ_DATABASE_URL


# Create a database engine from the given URL.
# SQLite needs special configuration.
def _make_engine(db_url: str):
    if db_url.startswith("sqlite"):
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False}
        )

    return create_engine(
        db_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=10,
    )


# Main database engine (reads + writes).
engine = _make_engine(DATABASE_URL)

# Read-only engine.
# If no separate read database exists,
# reuse the main engine.
read_engine = (
    engine
    if READ_DATABASE_URL == DATABASE_URL
    else _make_engine(READ_DATABASE_URL)
)

# Session factory for write operations.
local_session = sessionmaker(
    bind=engine,
    autoflush=False,
)

# Session factory for read operations.
local_read_session = sessionmaker(
    bind=read_engine,
    autoflush=False,
)


# Base class for all SQLAlchemy models.
class Base(DeclarativeBase):
    pass


# Dependency used in routes that write data.
def get_db():
    db = local_session()
    try:
        yield db
    finally:
        db.close()


# Dependency used in routes that only read data.
def get_read_db():
    db = local_read_session()
    try:
        yield db
    finally:
        db.close()
