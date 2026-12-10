"""Exercise the per-launch boundary and desktop diagnostic dispatch without hardware."""
import subprocess

from flask import Flask
import pytest

from resolveai import checks, desktop_api

@pytest.fixture
def desktop():
    app = Flask(__name__)
    desktop_api.enable(app, "http://127.0.0.1:18765", "session")
    return app.test_client()

def post(client,path,body,origin="http://127.0.0.1:18765",token="session"):
    return client.post("/api/desktop/"+path,base_url="http://127.0.0.1:18765",json=body,
                       headers={"X-ResolveAI-Session":token,"Origin":origin})

def test_blocks_foreign_and_missing_session(desktop):
    assert post(desktop,"check",{"id":"tools"},origin="https://example.org").status_code==403
    assert post(desktop,"check",{"id":"tools"},token="unused").status_code==403
    assert post(desktop,"check",{"id":"Get-Process"}).status_code==422

def test_recheck_takes_a_fresh_reading(desktop,monkeypatch):
    readings=iter(["headphones","speakers"])
    monkeypatch.setattr(desktop_api,"measure",lambda *_:next(readings))
    assert [post(desktop,"check",{"id":"audio"}).json["observation"] for _ in range(2)]==["headphones","speakers"]

def test_failure_is_not_a_measurement(desktop,monkeypatch):
    def denied(*_):
        raise PermissionError("Unavailable")
    monkeypatch.setattr(desktop_api,"measure",denied)
    assert post(desktop,"check",{"id":"display"}).status_code==422

def test_rejects_invalid_python_input(desktop):
    assert post(desktop,"check",{"id":"python","module":"os.system()","interpreter":"powershell.exe"}).status_code==422


def test_planning_does_not_read_pc_and_approval_reads_once(desktop, monkeypatch):
    calls = []
    def measure(kind, body):
        calls.append(kind)
        return "Default media output | Monitor"
    monkeypatch.setattr(desktop_api, "measure", measure)
    monkeypatch.setattr(desktop_api.model, "troubleshoot", lambda *a, **kw: pytest.fail("Unexpected upload"))
    plan = post(desktop, "plan", {"problem": "Silent headphones", "fallback": "audio"}).json
    assert plan["check"]["id"] == "audio" and plan["check"]["command"] and not calls
    assert post(desktop, "plan", {"problem": "Other", "fallback": "shell"}).json["check"] is None
    result = post(desktop, "check", {"id": plan["check"]["id"]}).json
    assert result["observation"] == "Default media output | Monitor" and calls == ["audio"]


def test_approved_review_uses_measured_output(desktop, monkeypatch):
    monkeypatch.setattr(desktop_api, "measure", lambda *_: "Available: 2 GiB of 16 GiB")
    def review(report, passages, lab, *, route):
        assert route.choice == "gemini-3.8-flash"
        assert "Available: 2 GiB of 16 GiB" in report and "IDE freezes" in report
        return {"diagnosis": "Memory is under pressure.", "steps": [{"instruction": "Check Task Manager."}]}
    monkeypatch.setattr(desktop_api.model, "troubleshoot", review)
    r = post(desktop, "check", {"id": "memory", "problem": "IDE freezes", "explain": True,
                                "model": "gemini-3.8-flash", "observation": "fake"}).json
    assert r["interpretation"] == "Memory is under pressure." and r["next"] == "Check Task Manager."

def test_check_timeout(monkeypatch):
    def timeout(*args,**kwargs):
        raise subprocess.TimeoutExpired(args,15)
    monkeypatch.setattr(subprocess,"run",timeout)
    with pytest.raises(ValueError,match="timed out"):
        checks.execute(["unused"])

def test_live_token_only(desktop,monkeypatch):
    from pydantic import SecretStr
    monkeypatch.setattr(desktop_api.settings(),"gemini_api_key",SecretStr("test-key"))
    import httpx
    import json
    def token(request):
        assert request.headers["x-goog-api-key"]=="test-key" and json.loads(request.content)["uses"]==1
        return httpx.Response(200,json={"name":"auth_tokens/test"})
    monkeypatch.setattr(desktop_api.model,"provider_client",lambda host,timeout: httpx.Client(transport=httpx.MockTransport(token)))
    response=post(desktop,"live",{})
    assert response.json["token"]=="auth_tokens/test" and b"test-key" not in response.data
