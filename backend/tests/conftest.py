import os
import tempfile
import uuid

# Must be set BEFORE the app is imported: tests use a throwaway SQLite file,
# no external Redis (the app must work without it), and no rate limits.
_tmp = tempfile.mkdtemp()
os.environ["APP_ENV"] = "development"
os.environ["SQLITE_DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["DATABASE_URL"] = ""
os.environ["SUPABASE_DATABASE_URL"] = ""
os.environ["UPSTASH_REDIS_REST_URL"] = ""
os.environ["UPSTASH_REDIS_REST_TOKEN"] = ""
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["BASE_URL"] = "http://localhost:8000"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-at-least-32-bytes-long"

import pytest
from fastapi.testclient import TestClient

from app.db.session import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def create_tables():
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def make_user(client):
    """Registers a brand-new user and returns their name and auth headers."""
    def _make():
        name = "u" + uuid.uuid4().hex[:10]
        r = client.post("/api/v1/auth/register", json={"username": name, "password": "password123"})
        assert r.status_code == 201
        return {"username": name, "headers": {"Authorization": f"Bearer {r.json()['access_token']}"}}
    return _make


@pytest.fixture
def make_admin(make_user):
    from app.cli import change_role
    def _make():
        user = make_user()
        assert change_role(user["username"], "admin")
        return user
    return _make


@pytest.fixture
def make_link(client):
    def _make(headers, url="https://example.com/page"):
        r = client.post("/api/v1/shorten", json={"url": url}, headers=headers)
        assert r.status_code == 201, r.text
        return r.json()
    return _make
