import pytest
from sqlalchemy import create_engine

from app.core.config import _normalize_database_url


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("postgres://user:pass@db.example.test/app", "postgresql+psycopg://user:pass@db.example.test/app"),
        ("postgresql://user:pass@db.example.test/app", "postgresql+psycopg://user:pass@db.example.test/app"),
        ("postgresql+psycopg://user:pass@db.example.test/app", "postgresql+psycopg://user:pass@db.example.test/app"),
        ("sqlite:///./shrink.db", "sqlite:///./shrink.db"),
    ],
)
def test_database_url_driver_normalization(source, expected):
    assert _normalize_database_url(source) == expected


def test_normalized_postgres_url_loads_psycopg_dialect():
    engine = create_engine(
        _normalize_database_url("postgresql://user:pass@db.example.test/app")
    )
    try:
        assert engine.dialect.name == "postgresql"
        assert engine.dialect.driver == "psycopg"
    finally:
        engine.dispose()
