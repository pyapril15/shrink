from app.api.routers import oauth
from app.core import config


def test_github_disabled_by_default(client):
    assert client.get("/api/v1/auth/providers").json() == {"github": False}
    assert client.get("/api/v1/auth/github/login", follow_redirects=False).status_code == 404


def _enable(monkeypatch):
    monkeypatch.setattr(config, "GITHUB_CLIENT_ID", "test-client-id")
    monkeypatch.setattr(config, "GITHUB_CLIENT_SECRET", "test-client-secret")


def test_login_redirects_to_github_with_state_cookie(client, monkeypatch):
    _enable(monkeypatch)
    assert client.get("/api/v1/auth/providers").json() == {"github": True}
    r = client.get("/api/v1/auth/github/login", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"].startswith("https://github.com/login/oauth/authorize?")
    assert "client_id=test-client-id" in r.headers["location"]
    assert "oauth_state=" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]


def test_callback_creates_user_and_returns_token_in_fragment(client, monkeypatch):
    _enable(monkeypatch)
    monkeypatch.setattr(oauth, "fetch_github_profile", lambda code: {"id": "777001", "login": "Octo-Cat"})
    client.cookies.set("oauth_state", "abc123")
    r = client.get("/api/v1/auth/github/callback?code=thecode&state=abc123", follow_redirects=False)
    assert r.status_code == 302
    location = r.headers["location"]
    assert "/#token=" in location                       # fragment: never sent to servers or logs
    token = location.split("#token=")[1]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["username"] == "gh_octo_cat"

    # logging in again finds the same user instead of creating a second one
    client.cookies.set("oauth_state", "again1")
    r2 = client.get("/api/v1/auth/github/callback?code=thecode&state=again1", follow_redirects=False)
    token2 = r2.headers["location"].split("#token=")[1]
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token2}"}).json()["id"] == me["id"]


def test_callback_rejects_wrong_state(client, monkeypatch):
    _enable(monkeypatch)
    monkeypatch.setattr(oauth, "fetch_github_profile", lambda code: pytest_fail())
    client.cookies.set("oauth_state", "expected")
    r = client.get("/api/v1/auth/github/callback?code=x&state=forged", follow_redirects=False)
    assert r.status_code == 302 and "#error=invalid_state" in r.headers["location"]


def pytest_fail():
    raise AssertionError("must not call GitHub when the state does not match")
