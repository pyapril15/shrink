import pytest


def test_shorten_requires_login(client):
    assert client.post("/api/v1/shorten", json={"url": "https://example.com"}).status_code == 401


def test_shorten_then_redirect_counts_a_click(client, make_user, make_link):
    user = make_user()
    link = make_link(user["headers"], "https://example.com/page")
    assert link["short_url"].endswith(link["short_code"])

    r = client.get(f"/{link['short_code']}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://example.com/page"

    # Redis is unavailable in tests, so this exercises the "write directly" fallback path
    stats = client.get(f"/api/v1/stats/{link['short_code']}", headers=user["headers"])
    assert stats.json()["click_count"] == 1


def test_my_links_only_shows_my_links_and_paginates(client, make_user, make_link):
    a, b = make_user(), make_user()
    first = make_link(a["headers"])
    second = make_link(a["headers"])
    mine = client.get("/api/v1/links", headers=a["headers"]).json()
    assert [l["short_code"] for l in mine] == [second["short_code"], first["short_code"]]  # newest first
    page = client.get("/api/v1/links?limit=1&offset=1", headers=a["headers"]).json()
    assert [l["short_code"] for l in page] == [first["short_code"]]
    assert client.get("/api/v1/links", headers=b["headers"]).json() == []
    assert client.get("/api/v1/links?limit=1000", headers=a["headers"]).status_code == 422


def test_stats_are_owner_only(client, make_user, make_link):
    owner, other = make_user(), make_user()
    link = make_link(owner["headers"])
    assert client.get(f"/api/v1/stats/{link['short_code']}", headers=other["headers"]).status_code == 404


def test_owner_can_delete_link(client, make_user, make_link):
    owner, other = make_user(), make_user()
    link = make_link(owner["headers"])
    assert client.delete(f"/api/v1/links/{link['short_code']}", headers=other["headers"]).status_code == 404
    assert client.delete(f"/api/v1/links/{link['short_code']}", headers=owner["headers"]).status_code == 204
    assert client.get(f"/{link['short_code']}", follow_redirects=False).status_code == 404


@pytest.mark.parametrize("path", ["/zzzzzz", "/favicon.ico", "/" + "a" * 50])
def test_unknown_or_junk_codes_404(client, path):
    assert client.get(path, follow_redirects=False).status_code == 404


@pytest.mark.parametrize("bad_url", [
    "http://localhost/x",
    "http://127.0.0.1/",
    "http://169.254.169.254/latest/meta-data",
    "http://192.168.1.10/",
    "http://user:pass@example.com/",
    "http://localhost:8000/abc",   # our own domain
    "ftp://example.com/file",
    "not a url",
])
def test_disallowed_urls_rejected(client, make_user, bad_url):
    user = make_user()
    r = client.post("/api/v1/shorten", json={"url": bad_url}, headers=user["headers"])
    assert r.status_code == 422
