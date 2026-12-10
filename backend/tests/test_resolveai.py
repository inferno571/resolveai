import pytest
from main import app
from resolveai import model
from resolveai.diagnose import GUIDES, REFERENCES


@pytest.fixture
def client():
    return app.test_client()


def ask(client, text, ai=False):
    r = client.post("/api/diagnose", json={"error": text, "use_model": ai})
    assert r.status_code == 200
    return r.json


@pytest.mark.parametrize("guide_id", list(GUIDES))
def test_all_guides_have_traceable_steps(client, guide_id):
    g = GUIDES[guide_id]
    result = ask(client, g["patterns"][0])
    assert result["guide"]["id"] == guide_id and result["matched_line"]
    for step in result["guide"]["steps"]:
        assert step["url"] == REFERENCES[step["reference"]]
        assert step["evidence"] and step["expected"]


def test_unknown_and_ambiguous(client):
    for text in ("AudioDeviceError: No audio output", "python pip git", "JSONDecodeError and IndentationError"):
        assert ask(client, text)["guide"] is None


def test_chained_exception_uses_final_error(client):
    msg = "ModuleNotFoundError: No module named 'foo'\nDuring handling of the above exception, another exception occurred:\nKeyError: 'bar'"
    assert ask(client, msg)["guide"] is None


def test_similar_wording_and_case_keys(client):
    assert ask(client, "My IDE reports a missing package")["guide"]["id"] == "interpreter"
    original = "ModuleNotFoundError: No module named 'numpy'"
    assert ask(client, original)["case_key"] == ask(client, "traceback\n" + original)["case_key"]
    assert ask(client, original)["case_key"] != ask(client, original.replace("numpy", "pandas"))["case_key"]


def test_opt_in_and_fallback(client, monkeypatch):
    calls = []
    def unavailable(query, candidates, **kwargs):
        calls.append(query)
        return None
    monkeypatch.setattr(model, "select_notes", unavailable)
    text = "fatal: not a git repository"
    assert ask(client, text)["guide"]["id"] == "repo" and not calls
    assert "fallback" in ask(client, text, True)["mode"] and calls == [text]
    monkeypatch.setattr(model, "select_notes", lambda *args, **kwargs: [])
    monkeypatch.setattr(model, "troubleshoot", lambda *args, **kwargs: {"id": "ai"})
    assert ask(client, text, True)["guide"]["id"] == "ai"


def test_unfamiliar_lab_error_uses_provider(client, monkeypatch):
    import json
    import httpx
    from pydantic import SecretStr
    monkeypatch.setattr(model.settings(), "openrouter_api_key", SecretStr("test"))
    factory = httpx.Client
    def complete(req):
        report = json.loads(json.loads(req.content)["messages"][1]["content"])
        assert report["lab"] == "Networks lab"
        assert "DHCP" in report["problem"]
        reply = {"title": "Compare leases", "diagnosis": "Check address assignment.",
                 "steps": [{"instruction": "Inspect the assigned address.", "expected": "A lab subnet address.",
                            "source_id": "fabricated"}]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(reply)}}]})
    monkeypatch.setattr(model, "provider_client", lambda host, timeout: factory(transport=httpx.MockTransport(complete), timeout=timeout))
    report = {"model": "openrouter", "error": "DHCP lease failed", "lab": "Networks lab"}
    result = client.post("/api/diagnose", json=report).json
    assert result["guide"]["id"] == "ai" and result["guide"]["steps"][0]["passages"] == []
    assert client.post("/api/diagnose", json={**report, "use_model": False}).json["guide"]["id"] == "lab"


@pytest.mark.parametrize("left,right,same", [
    (r"C:\Lab\python.exe", "c:/lab/python.exe", True),
    ("/usr/bin/python", "/lab/bin/python", False),
    ("/Lab/python", "/lab/python", False),
])
def test_interpreter_branch(client, left, right, same):
    r = client.post("/api/interpreters", json={"IDE path":left, "terminal path":right})
    assert r.json["same"] is same


def test_input_and_sources(client):
    assert client.post("/api/diagnose", json={"error":"   "}).status_code == 422
    assert client.post("/api/interpreters", json={"IDE path":"python","terminal path":"/bin/python"}).status_code == 422
    assert client.get("/api/health").json["name"] == "ResolveAI"
    assert {r["url"] for r in client.get("/api/sources").json["references"]} == set(REFERENCES.values())


@pytest.mark.parametrize("reply,expected", [('["repo"]', ["repo"]), ('[]', []), ('["invented"]', None), ('arbitrary command', None)])
def test_model_response_is_restricted(monkeypatch, reply, expected):
    import httpx
    from pydantic import SecretStr
    monkeypatch.setattr(model.settings(), "openrouter_api_key", SecretStr("test"))
    factory = httpx.Client
    def complete(request):
        return httpx.Response(200, json={"choices":[{"message":{"content":reply}}]})
    monkeypatch.setattr(model, "provider_client", lambda host, timeout: factory(transport=httpx.MockTransport(complete), timeout=timeout))
    assert model.select_notes("not a git repository", [{"id":"repo"}], route=model.TextRoute("openrouter")) == expected

def test_similar_cases_use_the_error_context(client):
    installed = ask(client, "ModuleNotFoundError: No module named 'x'. Package installed in a different interpreter.")
    typo = ask(client, "ModuleNotFoundError: No module named 'x'. Local module filename typo.")
    assert installed["related_case"]["id"] == "ide-environment"
    assert typo["related_case"]["id"] == "import-name"
    assert ask(client, "No module named 'x'")["guide"]["id"] == "interpreter"
