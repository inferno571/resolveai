import errno
import pytest

import launch_lab
from main import app
from resolveai.diagnose import GUIDES, diagnose
from resolveai.evidence import DOCUMENTS, PASSAGES, retrieve


@pytest.mark.parametrize("error", [PermissionError(errno.EACCES, "denied"), OSError(errno.EADDRINUSE, "busy")])
def test_preferred_port_fallback(monkeypatch, error):
    calls = []
    def bind(host, port, *args):
        assert host == "127.0.0.1"
        calls.append(port)
        if port:
            raise error
        return object()
    monkeypatch.setattr(launch_lab, "make_server", bind)
    assert launch_lab.open_server(app, 8765)
    assert calls == [8765, 18765, 28765, 0]


def test_all_ports_denied(monkeypatch):
    def deny(*args):
        err = OSError("Windows refused this port")
        err.winerror = 10013
        raise err
    monkeypatch.setattr(launch_lab, "make_server", deny)
    with pytest.raises(SystemExit, match="denied every available loopback port"):
        launch_lab.open_server(app, 8765)


def test_corpus_provenance():
    assert {p["document"] for p in PASSAGES.values()} == set(DOCUMENTS)
    assert len({d["url"] for d in DOCUMENTS.values()}) == len(DOCUMENTS)
    for p in PASSAGES.values():
        assert 0 < len(p["text"].split()) <= 110
        assert p["url"].split("#")[0] == DOCUMENTS[p["document"]]["url"]
        assert set(p["guides"]) <= GUIDES.keys()
    for d in DOCUMENTS.values():
        if d.get("workspace"):
            assert d["summary"] and d["version"] == "source note"
        else:
            assert len(d["input_sha256"]) == 64 and d["version"]


@pytest.mark.parametrize("query,doc,section", [
    ("Which executable is the Python interpreter using? sys.executable", "py-library-sys", "sys.executable"),
    ("git rev-parse --show-toplevel", "git-rev-parse", "--show-toplevel"),
    ("pip install --requirement", "pip-install", "--requirement"),
    ("JSONDecodeError", "py-library-json", "JSONDecodeError"),
    ("Path.cwd", "py-library-pathlib", "Path.cwd"),
    ("git remote get-url", "git-remote", "get-url"),
])
def test_top_passage(query, doc, section):
    first = retrieve(query)[0]
    assert first["document"] == doc and section in first["section"]


def test_every_step_displays_an_eligible_source_chunk():
    for guide in GUIDES.values():
        result = diagnose(guide["patterns"][0])
        for step in result["guide"]["steps"]:
            p, = step["passages"]
            assert PASSAGES[p["id"]]["text"] == p["text"]
            assert p["section"] in step["sections"] and p["document"] == step["document"]


def test_the_model_sees_the_retrieved_documents(monkeypatch):
    seen = []
    def select(query, candidates, **kwargs):
        seen.extend(candidates)
        return [candidates[0]["id"]]
    monkeypatch.setattr("resolveai.model.select_notes", select)
    result = diagnose("fatal: not a git repository", True)
    assert result["passages"] == seen[0]["passages"]
    assert all(PASSAGES[p["id"]]["text"] == p["text"] for p in result["passages"])


def test_source_search_api():
    c = app.test_client()
    assert c.get("/api/sources").json["passage_count"] == len(PASSAGES)
    assert c.post("/api/sources/search", json={"query":"alien breakfast pancakes"}).json["passages"] == []
    assert c.post("/api/sources/search", json={"query":"git remote get-url"}).json["passages"][0]["section"] == "git-remote get-url"

@pytest.mark.parametrize("lab, query, expected", [
    ("Programming lab", "GCC compile stage produces an object file", "gcc-stages"),
    ("Database lab", "SQLite foreign key constraint failed", "sqlite-constraints"),
    ("Networks lab", "nslookup DNS hostname fails to resolve", "windows-nslookup"),
    ("Digital electronics lab", "NAND gate truth table mismatch", "ti-nand"),
])
def test_lab_evidence_is_scoped_and_visible_offline(lab, query, expected):
    result = diagnose(query, False, lab)
    hits = result["lab_passages"]
    assert hits[0]["document"] == expected
    assert all(DOCUMENTS[p["document"]].get("workspace", "Programming lab") == lab for p in hits)
    assert app.test_client().post("/api/sources/search", json={"lab": lab, "query": query}).json["passages"] == hits[:3]
