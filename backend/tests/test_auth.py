def test_register_login_me(client, make_user):
    user = make_user()
    r = client.post("/api/v1/auth/login", json={"username": user["username"], "password": "password123"})
    assert r.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.status_code == 200
    assert me.json()["username"] == user["username"]
    assert me.json()["role"] == "user"


def test_duplicate_username_rejected(client, make_user):
    user = make_user()
    r = client.post("/api/v1/auth/register", json={"username": user["username"], "password": "password123"})
    assert r.status_code == 409


def test_wrong_password_and_unknown_user_look_identical(client, make_user):
    user = make_user()
    wrong = client.post("/api/v1/auth/login", json={"username": user["username"], "password": "nope-nope-1"})
    unknown = client.post("/api/v1/auth/login", json={"username": "ghost_user_xyz", "password": "nope-nope-1"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_weak_input_rejected(client):
    assert client.post("/api/v1/auth/register", json={"username": "ab", "password": "password123"}).status_code == 422
    assert client.post("/api/v1/auth/register", json={"username": "valid_name", "password": "short"}).status_code == 422


def test_protected_routes_need_a_valid_token(client):
    assert client.get("/api/v1/links").status_code == 401
    assert client.get("/api/v1/links", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_github_only_account_cannot_log_in_with_a_password(client):
    from app.db.session import SessionLocal
    from app.services import users
    with SessionLocal() as db:
        users.create_user(db, "gh_only_user", github_id="424242")
        db.commit()
    r = client.post("/api/v1/auth/login", json={"username": "gh_only_user", "password": "anything-123"})
    assert r.status_code == 401
