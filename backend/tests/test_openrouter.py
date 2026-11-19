import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from config import get_settings
from llm.openrouter_provider import OpenRouterProvider


MODEL = "nvidia/nemotron-3-ultra-550b-a55b:free"


@pytest.fixture
def provider(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openrouter_model", MODEL)
    return OpenRouterProvider()


def mock_openrouter(monkeypatch, respond):
    client_class = httpx.AsyncClient
    transport = httpx.MockTransport(respond)
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client_class(transport=transport, **kwargs))


def test_chat_completion(provider, monkeypatch):
    def respond(request):
        assert request.method == "POST"
        assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer test-key"
        body = json.loads(request.content)
        assert body["model"] == MODEL
        assert body["messages"] == [
            {"role": "system", "content": "Use evidence."},
            {"role": "user", "content": "Help with this error."},
        ]
        return httpx.Response(200, json={
            "model": MODEL, "usage": {"completion_tokens": 32},
            "choices": [{"message": {"content": "Check the interpreter.", "reasoning": "private"},
                         "finish_reason": "stop"}],
        })

    mock_openrouter(monkeypatch, respond)
    result = asyncio.run(provider.generate("Help with this error.", "Use evidence."))
    assert result.provider == "openrouter" and result.model == MODEL
    assert result.content == "Check the interpreter." and result.tokens_used == 32


@pytest.mark.parametrize(("status", "data", "message"), [
    (401, {"error": {"message": "upstream metadata"}}, "rejected the API key"),
    (429, {"error": {"code": 429}}, "rate limit"),
    (200, {"error": {"code": 503}}, "temporarily unavailable"),
    (200, {"choices": [{"message": {"content": "", "reasoning": "private"}}]}, "no answer"),
    (200, {"choices": [{"message": {"content": "partial"}, "finish_reason": "length"}]}, "token limit"),
])
def test_unsuccessful_completion(provider, monkeypatch, status, data, message):
    mock_openrouter(monkeypatch, lambda request: httpx.Response(status, json=data))
    with pytest.raises(ConnectionError, match=message):
        asyncio.run(provider.generate("test"))
