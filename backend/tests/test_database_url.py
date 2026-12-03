import pytest
from sqlalchemy import create_engine

from app.core.config import (
    _database_url_for_environment,
    _normalize_database_url,
)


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


def test_development_uses_sqlite_even_if_production_url_is_present():
    url = _database_url_for_environment(
        "development",
        {
            "DATABASE_URL": "postgresql://user:pass@db.example.test/app",
            "SUPABASE_DATABASE_URL": "postgresql://user:pass@db.example.test/app",
            "SQLITE_DATABASE_URL": "sqlite:////data/shrink.db",
        },
    )

    assert url == "sqlite:////data/shrink.db"


def test_production_uses_supabase_url_and_normalizes_driver():
    url = _database_url_for_environment(
        "production",
        {"SUPABASE_DATABASE_URL": "postgresql://user:pass@db.example.test/app"},
    )

    assert url == "postgresql+psycopg://user:pass@db.example.test/app"


def test_production_prefers_standard_database_url():
    url = _database_url_for_environment(
        "production",
        {
            "DATABASE_URL": "postgres://user:pass@db.example.test/app",
            "SUPABASE_DATABASE_URL": "postgres://other:pass@db.example.test/app",
        },
    )

    assert url == "postgresql+psycopg://user:pass@db.example.test/app"


def test_production_requires_a_database_url():
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        _database_url_for_environment("production", {})


def test_development_rejects_non_sqlite_url():
    with pytest.raises(RuntimeError, match="SQLITE_DATABASE_URL"):
        _database_url_for_environment(
            "development",
            {"SQLITE_DATABASE_URL": "postgresql://user:pass@db.example.test/app"},
        )
