import pytest

from app.api.limits import client_ip
from app.core import config
from app.infra import ratelimit
from app.services.shortcode import encode_base62
from app.services.useragent import parse_browser, parse_device, parse_referrer
from app.services.validators import validate_target_url


def test_base62():
    assert encode_base62(0) == "0"
    assert encode_base62(35) == "z"   # digits 0-9, then a-z, then A-Z
    assert encode_base62(61) == "Z"
    assert encode_base62(62) == "10"
    assert encode_base62(125) == "21"
    assert len({encode_base62(i) for i in range(5000)}) == 5000   # unique ids -> unique codes


def test_user_agent_parsing():
    assert parse_referrer("https://www.twitter.com/x") == "twitter.com"
    assert parse_referrer(None) == "Direct"
    edge = "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/120.0 Safari/537.36 Edg/120.0"
    assert parse_browser(edge) == "Edge"   # Edge also says "Chrome": order matters
    assert parse_device("curl/8.0") == "Bot"


@pytest.mark.parametrize("url", ["https://example.com/a?b=1", "http://8.8.8.8/", "https://sub.example.co.uk/x"])
def test_allowed_urls(url):
    validate_target_url(url)


@pytest.mark.parametrize("url", ["http://localhost/", "http://10.0.0.5/", "http://[::1]/", "http://[::ffff:127.0.0.1]/",
                                 "http://printer.local/", "http://u:p@example.com/", "http://" + "a" * 2100 + ".com"])
def test_blocked_urls(url):
    with pytest.raises(ValueError):
        validate_target_url(url)


def test_rate_counter_counts_up():
    first = ratelimit.hit("rl:test:counter", 60)[0]
    assert [ratelimit.hit("rl:test:counter", 60)[0] for _ in range(2)] == [first + 1, first + 2]


def test_login_rate_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_ENABLED", True)
    ratelimit._local.clear()
    body = {"username": "nobody_here", "password": "wrong-password-1"}
    for _ in range(10):   # the limit is 10 attempts per window
        assert client.post("/api/v1/auth/login", json=body).status_code == 401
    r = client.post("/api/v1/auth/login", json=body)
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) > 0
    ratelimit._local.clear()


def test_forwarded_header_only_trusted_when_configured(monkeypatch):
    class Req:
        headers = {"x-forwarded-for": "203.0.113.9, 10.0.0.1"}
        client = type("C", (), {"host": "172.18.0.5"})()
    monkeypatch.setattr(config, "TRUST_PROXY_HEADERS", False)
    assert client_ip(Req()) == "172.18.0.5"    # a client could have faked the header
    monkeypatch.setattr(config, "TRUST_PROXY_HEADERS", True)
    assert client_ip(Req()) == "203.0.113.9"
