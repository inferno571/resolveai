import codecs
import csv
import io

import httpx
import pytest

from main import app
from rowcheck.inspect_file import MAX_BYTES
from rowcheck.references import PASSAGES, SOURCES, search
from rowcheck import model


@pytest.fixture
def client():
    return app.test_client()


def inspect(client, data, dialect="auto"):
    result = client.post("/api/inspect?dialect=" + dialect, data=data)
    assert result.status_code == 200, result.json
    return result.json


def test_clean_upload_and_real_sources(client):
    report = inspect(client, b'id,name\r\n01,"Singh, A"\r\n')
    assert report["findings"] == [] and report["rows"] == 1 and report["columns"] == 2
    assert client.get("/api/health").json["name"] == "Rowcheck"
    assert len(client.get("/api/sources").json["sources"]) == 3
    assert all(p["source"] in SOURCES for p in PASSAGES.values())


@pytest.mark.parametrize("sep", [";", "\t", "|"])
def test_corrected_download_preserves_every_cell(client, sep):
    table = [["sku", "note", "stock"], ["001", 'Line 1\r\nLine 2, with "quotes"', " 2 "],
             ["002", "नमस्ते", ""]]
    stream = io.StringIO(newline="")
    csv.writer(stream, delimiter=sep).writerows(table)
    original = codecs.BOM_UTF8 + stream.getvalue().encode("utf-8")
    report = inspect(client, original)
    assert report["can_export"]
    assert {f["id"] for f in report["findings"]} == {"bom", "delimiter"}
    fixed = client.post("/api/normalize", data=original)
    assert fixed.status_code == 200
    assert list(csv.reader(io.StringIO(fixed.data.decode(), newline=""))) == table
    assert inspect(client, fixed.data)["findings"] == []


def test_bom_only_does_not_rewrite_records(client):
    content = b'"index","note"\n001,"  x "'
    assert client.post("/api/normalize", data=codecs.BOM_UTF8 + content).data == content


@pytest.mark.parametrize("data, key", [
    (b'a,b\n1,2,3\n', "width"), (b'a,b\n1\n', "width"),
    (b'a,a\n1,2\n', "duplicate"), (b'a,\n1,2\n', "blank"),
    (b'\xff\xfe', "encoding"), (b'a,b\n1,"never closed', "quotes"),
    (b'a,b\n1,abc"bad', "quotes"), (b'a,b\n1,"abc"extra', "quotes"),
    (b'a,b\n\n', "width"),
])
def test_unsupported_repairs_are_blocked(client, data, key):
    report = inspect(client, data)
    finding = next(f for f in report["findings"] if f["id"] == key)
    assert finding["blocking"] and finding["citation"]["url"].startswith("https://")
    assert not report["can_export"]
    assert client.post("/api/normalize", data=data).status_code == 409


def test_physical_line_numbers_for_multiline_csv(client):
    data = b'id,value\r\n1,"two\r\nlines"\r\n2,x,y\r\n'
    report = inspect(client, data)
    assert report["findings"][0]["lines"] == [4]
    assert [row["line"] for row in report["preview"]] == [1, 2, 4]


def test_ambiguous_separator_requires_choice(client):
    data = b'code;item,description\n007;Blue,ink\n'
    assert inspect(client, data)["findings"][0]["id"] == "ambiguous"
    report = inspect(client, data, "semicolon")
    assert report["can_export"] and report["columns"] == 2


def test_quoted_punctuation_in_header(client):
    report = inspect(client, b'id,"x"";y"\n1,2\n')
    assert report["findings"] == [] and report["columns"] == 2


def test_issue_after_preview_is_detected(client):
    report = inspect(client, b'x,y\n' + b'1,2\n' * 1000 + b'late\n')
    assert len(report["preview"]) == 7
    assert report["findings"][0]["lines"] == [1002]


@pytest.mark.parametrize("data,status", [(b'', 422), (b'\x00x', 422), (b'x' * (MAX_BYTES + 1), 413),
                                         (b'x\n' * 50002, 422), (b'x,' * 256 + b'x', 422)],
                         ids=["empty", "binary", "too-large", "too-many-rows", "too-many-columns"])
def test_input_limits(client, data, status):
    assert client.post("/api/inspect", data=data).status_code == status


@pytest.mark.parametrize("question,expected", [
    ("Why is my first header invisible?", "bom"), ("Why are my columns shifted?", "width"),
    ("Which separator should I use?", "delimiter"), ("Can I trim trailing spaces?", "whitespace"),
    ("How do I handle a double quote?", "quotes"), ("Which character encoding?", "encoding"),
    ("What keys does a dictionary use?", "header"), ("Why do physical line numbers differ?", "line")
])
def test_retrieval_top_result(question, expected):
    assert search(question)[0] == expected


def test_unknown_question_and_invalid_payloads(client):
    assert client.post("/api/references", json={"question": "How do I make pancakes?"}).json["citations"] == []
    assert client.post("/api/references", json={"question": "  "}).status_code == 422
    assert client.post("/api/references", json=[]).status_code == 400


@pytest.mark.parametrize("content,mode,ids", [
    ('["bom"]', "Model-selected source notes", ["bom"]),
    ('[]', "Model-selected source notes", []),
    ('["invented"]', "Source search · model unavailable", ["bom"]),
    ('Invented advice', "Source search · model unavailable", ["bom"]),
])
def test_only_retrieved_model_selections_are_rendered(client, monkeypatch, content, mode, ids):
    from pydantic import SecretStr
    monkeypatch.setattr(model.settings(), "openrouter_api_key", SecretStr("test"))
    real_client = httpx.Client
    def complete(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})
    monkeypatch.setattr(model.httpx, "Client",
                        lambda **kw: real_client(transport=httpx.MockTransport(complete), **kw))
    answer = client.post("/api/references", json={"question": "hidden signature", "use_model": True}).json
    assert answer["mode"] == mode
    assert [p["id"] for p in answer["citations"]] == ids
    assert all(p["note"] == PASSAGES[p["id"]]["note"] for p in answer["citations"])
