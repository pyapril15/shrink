from unittest.mock import Mock

import pytest

from app.core.redis_client import UpstashRedisClient, UpstashRedisError


@pytest.fixture
def client():
    client = UpstashRedisClient("https://example.upstash.io", "test-token")
    client._http = Mock()
    return client


def test_xadd_uses_upstash_rest_command(client):
    client._http.post.return_value.json.return_value = {"result": "123-0"}

    assert client.xadd("clicks:stream", {"event_id": "abc"}, maxlen=100) == "123-0"

    client._http.post.assert_called_once_with(
        "https://example.upstash.io",
        json=["XADD", "clicks:stream", "MAXLEN", "~", 100, "*", "event_id", "abc"],
    )


def test_xreadgroup_normalizes_rest_stream_response(client):
    client._http.post.return_value.json.return_value = {
        "result": [
            [
                "clicks:stream",
                [["123-0", ["event_id", "abc", "url_id", "7"]]],
            ]
        ]
    }

    assert client.xreadgroup(
        "click-workers", "worker-1", {"clicks:stream": ">"}, count=10
    ) == [
        ("clicks:stream", [("123-0", {"event_id": "abc", "url_id": "7"})])
    ]


def test_xautoclaim_normalizes_claimed_entries(client):
    client._http.post.return_value.json.return_value = {
        "result": ["0-0", [["123-0", ["event_id", "abc"]]], []]
    }

    assert client.xautoclaim(
        "clicks:stream", "click-workers", "worker-1", 60_000, "0-0", 10
    ) == ["0-0", [("123-0", {"event_id": "abc"})], []]


def test_xpending_preserves_delivery_count(client):
    client._http.post.return_value.json.return_value = {
        "result": [["123-0", "worker-1", 1000, 3]]
    }

    assert client.xpending("clicks:stream", "click-workers", "123-0", "123-0", 1) == [
        ["123-0", "worker-1", 1000, 3]
    ]


def test_rest_errors_are_reported(client):
    client._http.post.return_value.json.return_value = {"error": "ERR invalid command"}

    with pytest.raises(UpstashRedisError, match="invalid command"):
        client.ping()
