def test_liveness_and_readiness(client):
    assert client.get("/livez").json() == {"status": "alive"}
    ready = client.get("/readyz")
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ok" and body["database"] == "up"
    assert body["cache"] == "down"   # no Redis in tests, and the app still works
    assert client.get("/health").status_code == 200  # alias kept for simple load balancers


def test_request_id_is_generated_and_echoed(client):
    assert client.get("/livez").headers["x-request-id"]
    assert client.get("/livez", headers={"x-request-id": "trace-me-123"}).headers["x-request-id"] == "trace-me-123"


def test_metrics_use_route_templates_not_raw_paths(client):
    client.get("/zzzzzz")                       # a 404 redirect lookup
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert 'route="/{code}"' in body            # one series for ALL short codes
    assert "zzzzzz" not in body                 # never one series per code
    assert "redirects_total" in body


def test_unhandled_errors_return_a_safe_json_body(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    def boom(code):
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr("app.infra.cache.lookup", boom)   # make the redirect route blow up
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/abc123")
    assert r.status_code == 500
    assert "secret internal detail" not in r.text   # details go to the log, not to the client
    assert "request_id" in r.json()
