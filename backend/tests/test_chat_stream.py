import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import UserMessageRequest, app, history, post_chat_stream

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_history():
    history.clear()
    yield
    history.clear()


def read_events(response) -> list[dict]:
    blocks = response.text.split("\n\n")
    return [json.loads(b.removeprefix("data: ")) for b in blocks if b.strip()]


def test_stream_sends_tokens_then_fin(monkeypatch):
    async def fake_stream(messages):
        for piece in ["Bon", "jour", " !"]:
            yield piece

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    response = client.post("/chat/stream", json={"content": "Salut"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert read_events(response) == [
        {"type": "token", "texte": "Bon"},
        {"type": "token", "texte": "jour"},
        {"type": "token", "texte": " !"},
        {"type": "fin"},
    ]


def test_stream_saves_full_answer_in_history(monkeypatch):
    async def fake_stream(messages):
        for piece in ["Bon", "jour"]:
            yield piece

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    client.post("/chat/stream", json={"content": "Salut"})

    assert [(m.role, m.content) for m in history] == [
        ("user", "Salut"),
        ("assistant", "Bonjour"),
    ]


def test_stream_sends_previous_messages_to_model(monkeypatch):
    received_calls = []

    async def fake_stream(messages):
        received_calls.append(list(messages))
        yield "ok"

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    client.post("/chat/stream", json={"content": "Premier"})
    client.post("/chat/stream", json={"content": "Deuxième"})

    assert [m.content for m in received_calls[1]] == ["Premier", "ok", "Deuxième"]


def test_stream_ollama_down_sends_erreur_and_keeps_history(monkeypatch):
    async def fake_stream(messages):
        raise ConnectionError()
        yield  # rend la fonction génératrice

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    response = client.post("/chat/stream", json={"content": "Salut"})

    assert response.status_code == 200
    assert read_events(response) == [
        {"type": "erreur", "message": "Le modèle local est indisponible"},
    ]
    assert history == []


def test_stream_rejects_empty_message():
    response = client.post("/chat/stream", json={"content": "   "})
    assert response.status_code == 422


def test_stream_connection_lost_after_first_token(monkeypatch):
    # Exception réellement levée par httpx quand Ollama coupe la connexion
    # au milieu de la réponse (relevée en coupant un faux serveur Ollama).
    async def fake_stream(messages):
        yield "Bon"
        raise httpx.RemoteProtocolError(
            "peer closed connection without sending complete message body"
        )

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    response = client.post("/chat/stream", json={"content": "Salut"})

    assert read_events(response) == [
        {"type": "token", "texte": "Bon"},
        {"type": "erreur", "message": "La connexion avec le modèle a été interrompue"},
    ]
    assert history == []


class DisconnectAfterFirstToken:
    """Fausse requête : le client coupe la connexion (Stop) après le 1er token."""

    def __init__(self):
        self.checks = 0

    async def is_disconnected(self):
        self.checks += 1
        return self.checks > 1


def test_stop_leaves_history_unchanged_and_closes_ollama_stream(monkeypatch):
    ollama_stream_closed = False

    async def fake_stream(messages):
        nonlocal ollama_stream_closed
        try:
            for piece in ["Bon", "jour", " !"]:
                yield piece
        finally:
            ollama_stream_closed = True

    monkeypatch.setattr("app.main.stream_ollama", fake_stream)

    async def run_until_stop():
        response = await post_chat_stream(
            UserMessageRequest(content="Salut"), DisconnectAfterFirstToken()
        )
        return [chunk async for chunk in response.body_iterator]

    chunks = asyncio.run(run_until_stop())

    assert chunks == ['data: {"type":"token","texte":"Bon"}\n\n']
    assert history == []
    assert ollama_stream_closed
