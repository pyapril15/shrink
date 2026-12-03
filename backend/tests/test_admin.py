def test_admin_routes_need_the_admin_role(client, make_user):
    user = make_user()
    assert client.get("/api/v1/admin/users").status_code == 401                       # not logged in
    assert client.get("/api/v1/admin/users", headers=user["headers"]).status_code == 403  # logged in, wrong role
    assert client.get("/api/v1/admin/audit-logs", headers=user["headers"]).status_code == 403


def test_admin_lists_users(client, make_admin, make_user):
    admin, regular = make_admin(), make_user()
    r = client.get("/api/v1/admin/users", headers=admin["headers"])
    assert r.status_code == 200
    by_name = {u["username"]: u for u in r.json()}
    assert by_name[admin["username"]]["role"] == "admin"
    assert by_name[regular["username"]]["role"] == "user"


def test_disabled_link_returns_410_until_enabled(client, make_admin, make_user, make_link):
    admin, owner = make_admin(), make_user()
    code = make_link(owner["headers"])["short_code"]
    assert client.get(f"/{code}", follow_redirects=False).status_code == 307

    assert client.post(f"/api/v1/admin/links/{code}/disable", headers=owner["headers"]).status_code == 403
    assert client.post(f"/api/v1/admin/links/{code}/disable", headers=admin["headers"]).status_code == 200
    assert client.get(f"/{code}", follow_redirects=False).status_code == 410

    assert client.post(f"/api/v1/admin/links/{code}/enable", headers=admin["headers"]).status_code == 200
    assert client.get(f"/{code}", follow_redirects=False).status_code == 307


def test_security_events_are_audited(client, make_admin, make_user, make_link):
    admin, owner = make_admin(), make_user()
    code = make_link(owner["headers"])["short_code"]
    client.post(f"/api/v1/admin/links/{code}/disable", headers=admin["headers"])
    client.post("/api/v1/auth/login", json={"username": owner["username"], "password": "wrong-pass-1"})

    logs = client.get("/api/v1/admin/audit-logs?limit=200", headers=admin["headers"]).json()
    actions = {(l["action"], l["target"]) for l in logs}
    assert ("link.create", code) in actions
    assert ("link.disable", code) in actions
    assert any(l["action"] == "auth.login_failed" for l in logs)
    disable = next(l for l in logs if l["action"] == "link.disable" and l["target"] == code)
    assert disable["actor"] == admin["username"]

    only_disables = client.get("/api/v1/admin/audit-logs?action=link.disable", headers=admin["headers"]).json()
    assert only_disables and all(l["action"] == "link.disable" for l in only_disables)
