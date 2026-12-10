import json

import httpx
import pytest
from pydantic import SecretStr

from main import app
from resolveai import model


@pytest.mark.parametrize("choice, google_status, expected", [
    (model.HYDROGEN, 200, [model.HYDROGEN]),
    (model.FLASH_LITE, 200, [model.FLASH_LITE]),
    (model.FLASH, 200, [model.FLASH]),
    (model.HYDROGEN, 403, [model.HYDROGEN]),
    ("openrouter", 200, ["nvidia-test"]),
])
def test_text_routes(monkeypatch, choice, google_status, expected):
    monkeypatch.setattr(model.settings(), "openrouter_api_key", SecretStr("test-router"))
    monkeypatch.setattr(model.settings(), "gemini_api_key", SecretStr("test-google"))
    monkeypatch.setattr(model.settings(), "openrouter_model", "nvidia-test")
    called = []
    def respond(request):
        payload = json.loads(request.content)
        called.append(payload["model"])
        if request.url.host == "openrouter.ai":
            assert request.headers["authorization"] == "Bearer test-router"
            return httpx.Response(200, json={"choices": [{"message": {"content": '["repo"]'}}]})
        assert request.url.path == "/v1beta/interactions"
        assert request.headers["x-goog-api-key"] == "test-google" and payload["store"] is False
        assert payload["response_format"]["mime_type"] == "application/json"
        return httpx.Response(google_status, json={"steps": [{"type": "model_output", "content": [
            {"type": "text", "text": '["repo"]' if google_status == 200 else "invalid"}]}]})
    factory = httpx.Client
    monkeypatch.setattr(model, "provider_client", lambda host, timeout: factory(transport=httpx.MockTransport(respond), timeout=timeout))
    route = model.TextRoute(choice)
    selection = model.select_notes("problem", [{"id": "repo"}], route=route)
    assert called == expected
    if choice == model.HYDROGEN and google_status == 403:
        assert selection is None and route.used is None and "403" in route.error
    else:
        assert selection == ["repo"] and route.used == called[-1]


@pytest.mark.parametrize("name", ["auto", "unlisted", "openai/gpt-oss-120b:free"])
def test_invalid_model_is_rejected(name):
    response = app.test_client().post("/api/diagnose", json={"error": "test", "model": name})
    assert response.status_code == 422


def test_https_proxy_precedes_unused_socks_proxy(monkeypatch):
    seen = []
    monkeypatch.setattr(model, "getproxies", lambda: {"all":"socks5h://other:1080","https":"http://gateway:8080"})
    monkeypatch.setattr(model, "proxy_bypass", lambda host: False)
    def transport(proxy):
        seen.append(proxy)
        return httpx.MockTransport(lambda req: httpx.Response(200))
    monkeypatch.setattr(httpx, "HTTPTransport", transport)
    with model.provider_client("generativelanguage.googleapis.com", 5) as client:
        assert client.get("https://generativelanguage.googleapis.com").status_code == 200
    assert seen == ["http://gateway:8080"]


@pytest.mark.parametrize("code,message,expected", [
    (403, "Your API key was reported as leaked", "exposed"),
    (429, "", "quota"),
    (503, "", "service error"),
])
def test_google_errors_explain_failures_without_echoing_secrets(code,message,expected):
    response = httpx.Response(code,json={"error":{"message":message+" private-value"}})
    detail = model.google_failure(response)
    assert expected in detail and str(code) in detail and "private-value" not in detail


def test_depleted_prepayment_from_interactions():
    response = httpx.Response(402, json=[{"error":{"status":"RESOURCE_EXHAUSTED",
        "message":"Your prepayment credits are depleted."}}])
    assert "prepaid credits are depleted" in model.google_failure(response)
