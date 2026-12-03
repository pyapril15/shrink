import pytest
from starlette.websockets import WebSocketDisconnect


def test_websocket_rejects_a_bad_token(client):
    with client.websocket_connect("/api/v1/ws/links/abc123") as ws:
        ws.send_json({"token": "garbage"})
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    assert closed.value.code == 4401


def test_websocket_rejects_other_peoples_links(client, make_user, make_link):
    owner, other = make_user(), make_user()
    code = make_link(owner["headers"])["short_code"]
    token = other["headers"]["Authorization"].split(" ")[1]
    with client.websocket_connect(f"/api/v1/ws/links/{code}") as ws:
        ws.send_json({"token": token})
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_json()
    assert closed.value.code == 4404


def test_websocket_delivers_clicks_without_upstash(client, make_user, make_link):
    user = make_user()
    link = make_link(user["headers"])
    code = link["short_code"]
    token = user["headers"]["Authorization"].split(" ")[1]
    with client.websocket_connect(f"/api/v1/ws/links/{code}") as ws:
        ws.send_json({"token": token})
        assert ws.receive_json() == {"type": "ready"}
        response = client.get(f"/{code}", follow_redirects=False)
        assert response.status_code == 307
        message = ws.receive_json()
    assert message["type"] == "click"
    assert message["url_id"] > 0
    assert "ts" in message
