import json
from types import SimpleNamespace

import pytest

from app.core import config
from app.services import assistant


class FakeInteractions:
    def __init__(self, output):
        self.output = output
        self.arguments = None

    def create(self, **kwargs):
        self.arguments = kwargs
        return SimpleNamespace(output_text=json.dumps(self.output))


class FakeGeminiClient:
    def __init__(self, output):
        self.interactions = FakeInteractions(output)
        self.closed = False

    def close(self):
        self.closed = True


def install_fake_gemini(monkeypatch, output):
    fake = FakeGeminiClient(output)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(assistant.genai, "Client", lambda **_: fake)
    return fake


def test_assistant_requires_authentication(client):
    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Summarize my links"},
    )
    assert response.status_code == 401


def test_assistant_requires_gemini_api_key(client, make_user, monkeypatch):
    user = make_user()
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")

    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Summarize my links"},
        headers=user["headers"],
    )

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_assistant_returns_suggestions_without_applying_them(
    client, make_user, make_link, monkeypatch
):
    user = make_user()
    make_link(user["headers"])
    fake = install_fake_gemini(monkeypatch, {
        "message": "I can prepare this link for you.",
        "actions": [{
            "type": "create_link",
            "reason": "You asked to shorten this destination.",
            "url": "https://example.com/new",
            "short_code": None,
        }],
    })

    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Shorten https://example.com/new"},
        headers=user["headers"],
    )

    assert response.status_code == 200
    assert response.json()["actions"][0]["url"] == "https://example.com/new"
    assert len(client.get("/api/v1/links", headers=user["headers"]).json()) == 1
    assert fake.interactions.arguments["store"] is False
    sent_context = json.loads(fake.interactions.arguments["input"])["account_context"]
    assert "original_url" not in json.dumps(sent_context)
    assert "username" not in json.dumps(sent_context)
    assert fake.closed


def test_assistant_rejects_unsafe_generated_destination(
    client, make_user, monkeypatch
):
    user = make_user()
    install_fake_gemini(monkeypatch, {
        "message": "Here is a suggested link.",
        "actions": [{
            "type": "create_link",
            "reason": "Shorten this destination.",
            "url": "http://127.0.0.1/",
            "short_code": None,
        }],
    })

    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Shorten an unsafe destination"},
        headers=user["headers"],
    )

    assert response.status_code == 502
    assert "invalid suggestion" in response.json()["detail"]


def test_assistant_delete_suggestions_require_ownership_and_confirmation(
    client, make_user, make_link, monkeypatch
):
    owner, other = make_user(), make_user()
    owned_link = make_link(owner["headers"])
    install_fake_gemini(monkeypatch, {
        "message": "This unused link may be a cleanup candidate.",
        "actions": [{
            "type": "delete_link",
            "reason": "It has no recorded clicks.",
            "url": None,
            "short_code": owned_link["short_code"],
        }],
    })

    response = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Suggest cleanup"},
        headers=owner["headers"],
    )

    assert response.status_code == 200
    assert response.json()["actions"][0]["short_code"] == owned_link["short_code"]
    assert len(client.get("/api/v1/links", headers=owner["headers"]).json()) == 1

    foreign_link = make_link(other["headers"])
    install_fake_gemini(monkeypatch, {
        "message": "Delete this link.",
        "actions": [{
            "type": "delete_link",
            "reason": "This link can be removed.",
            "url": None,
            "short_code": foreign_link["short_code"],
        }],
    })
    rejected = client.post(
        "/api/v1/assistant/chat",
        json={"message": "Clean up links"},
        headers=owner["headers"],
    )
    assert rejected.status_code == 502
    assert client.get(
        f"/api/v1/stats/{foreign_link['short_code']}",
        headers=other["headers"],
    ).status_code == 200
