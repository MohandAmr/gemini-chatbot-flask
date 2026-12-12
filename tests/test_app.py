"""API tests with a fake model client: no API key or network needed.  python -m pytest"""

import pytest

from app import create_app
from chatbot import ChatService


class EchoClient:
    def __init__(self):
        self.calls = []

    def complete(self, history):
        self.calls.append(history)
        return f"echo: {history[-1]['text']}"


class FailingClient:
    def complete(self, history):
        raise TimeoutError("model timed out")


@pytest.fixture
def client_and_model():
    model = EchoClient()
    app = create_app(ChatService(model, max_turns=2))
    app.testing = True
    return app.test_client(), model


def test_chat_returns_reply(client_and_model):
    client, _ = client_and_model
    res = client.post("/api/chat", json={"message": "hello"})
    assert res.status_code == 200
    assert res.get_json() == {"reply": "echo: hello"}


def test_history_is_sent_to_model(client_and_model):
    client, model = client_and_model
    client.post("/api/chat", json={"message": "first"})
    client.post("/api/chat", json={"message": "second"})
    roles = [m["role"] for m in model.calls[-1]]
    assert roles == ["user", "model", "user"]


def test_history_is_trimmed(client_and_model):
    client, _ = client_and_model
    for i in range(5):
        client.post("/api/chat", json={"message": f"m{i}"})
    history = client.get("/api/history").get_json()["messages"]
    assert len(history) == 4  # max_turns=2 -> 4 messages
    assert history[-1]["text"] == "echo: m4"


def test_reset_clears_history(client_and_model):
    client, _ = client_and_model
    client.post("/api/chat", json={"message": "hi"})
    client.post("/api/reset")
    assert client.get("/api/history").get_json()["messages"] == []


@pytest.mark.parametrize("body", [{}, {"message": "   "}, {"message": "x" * 5000}])
def test_invalid_messages_rejected(client_and_model, body):
    client, _ = client_and_model
    assert client.post("/api/chat", json=body).status_code == 400


def test_separate_sessions_have_separate_history():
    app = create_app(ChatService(EchoClient()))
    a, b = app.test_client(), app.test_client()
    a.post("/api/chat", json={"message": "only in a"})
    assert b.get("/api/history").get_json()["messages"] == []


def test_model_failure_returns_502():
    app = create_app(ChatService(FailingClient()))
    res = app.test_client().post("/api/chat", json={"message": "hi"})
    assert res.status_code == 502
    assert "TimeoutError" in res.get_json()["error"]
