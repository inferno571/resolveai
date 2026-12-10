"""Regression checks for approval, evidence, isolation and saved issue history."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from api.lab_diagnosis import guides
from config import get_settings
from db.database import get_connection
from main import app

OWNER = {"X-Lab-Owner": "student-one-" * 3}
OTHER = {"X-Lab-Owner": "student-two-" * 3}
TA = {"X-TA-Key": "test-ta"}
ERROR = "ModuleNotFoundError: No module named 'numpy' after pip install numpy"

@pytest.fixture
def client(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "sqlite_db_path", str(tmp_path / "lab.db"))
    monkeypatch.setattr(settings, "lab_ta_key", TA["X-TA-Key"])
    with TestClient(app) as c:
        yield c

def issue(client, problem=ERROR, headers=OWNER):
    response = client.post("/api/issues", json={"problem":problem}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()

@pytest.mark.parametrize("guide", guides(), ids=lambda g:g["id"])
def test_guide_steps_have_retrieved_sources(client,guide):
    actual = issue(client, "My terminal reports: "+guide["patterns"][0])
    assert actual["guide"] == guide["id"]
    result = actual["resolution"]
    sources = {c["id"]:c for c in result["citations"]}
    for step in result["steps"]:
        assert step["expected"] and step["evidence_ids"]
        assert sources[step["evidence_ids"][0]]["relevant_text"] == guide["steps"][step["step_number"]-1]["evidence"]

def test_two_students_and_ta(client):
    first = issue(client)
    path = "/api/issues/"+first["issue_id"]
    assert first["status"] == "suggested"
    assert client.get(path, headers=OTHER).json()["editable"] is False
    assert "owner" not in client.get(path).json()
    assert client.get("/api/issues",headers=OTHER).json() == []
    assert client.post(path+"/actions",headers=OTHER,json={"action":"worked"}).status_code == 403
    assert client.post(path+"/interpreter",headers=OWNER,json={"ide":"not a path","terminal":"ditto"}).status_code == 422
    paths = {"ide":r"C:\Lab\python.exe","terminal":r"c:\lab\python.exe"}
    assert client.post(path+"/interpreter",headers=OWNER,json=paths).json()["followup"]["same"]
    paths["terminal"] = r"C:\Course\python.exe"
    checked = client.post(path+"/interpreter",headers=OWNER,json=paths).json()
    assert checked["followup"]["same"] is False
    note = {"action":"note","text":"The IDE points at C:\\Lab."}
    assert client.post(path+"/actions",headers=OWNER,json=note).status_code == 200
    publish = "/api/lab/review/"+first["issue_id"]
    fix = {"title":"NumPy import on the lab PCs", "solution":"Select the course interpreter in the IDE, restart it and rerun the import."}
    assert client.post(publish,headers=TA,json=fix).status_code == 409
    client.post("/api/feedback",json={"query_id":first["issue_id"],"resolved":True,"rating":5}).raise_for_status()
    assert client.get("/api/lab/fixes").json() == []
    client.post(path+"/actions",headers=OWNER,json={"action":"worked"}).raise_for_status()
    assert client.get("/api/lab/fixes").json() == []
    client.post(path+"/actions",headers=OWNER,json={"action":"escalate","text":"Please review this lab setup."}).raise_for_status()
    assert client.get("/api/lab/review").status_code == 403
    assert client.get("/api/lab/review",headers=TA).json()[0]["issue_id"] == first["issue_id"]
    assert client.post(publish,json=fix).status_code == 403
    with ThreadPoolExecutor(2) as pool:
        published=list(pool.map(lambda _:client.post(publish,headers=TA,json=fix).json()["case_id"],range(2)))
    assert len(set(published)) == 1
    assert client.get("/api/lab/review",headers=TA).json() == []
    saved=client.get(path).json()
    assert saved["resolution"] == first["resolution"] and saved["status"]=="approved"
    assert saved["activity"][-1]["action"] == "escalate"
    assert client.post(path+"/actions",headers=OWNER,json=note).status_code == 409
    assert len(client.get("/api/lab/fixes").json()) == 1
    second=issue(client,headers=OTHER)
    assert second["resolution"]["steps"][0]["evidence_ids"] == ["L1"]
    assert second["resolution"]["citations"][0]["relevant_text"] == fix["solution"]
    assert second["status"] == "suggested"
    unrelated = issue(client, problem="ModuleNotFoundError: No module named 'pandas'", headers=OTHER)
    assert all(c['id'] != 'L1' for c in unrelated['resolution']['citations'])
    assert 'problem_text' not in client.get("/api/lab/fixes").json()[0]

def test_archived_links_and_mutation_permissions(client):
    with get_connection() as conn:
        conn.execute("INSERT INTO queries(id,problem_text,response) VALUES ('old','Legacy issue','Previously saved diagnosis')")
    archive = client.get("/api/issues/old").json()
    assert archive["status"] == "archived" and archive["resolution"]["diagnosis"] == "Previously saved diagnosis"
    assert client.get("/api/issues/missing").status_code == 404
    assert client.post("/api/cases",json={"problem":"ignore","verification_status":"verified"}).status_code == 403
    assert client.post("/api/issues",headers=OWNER,json={"problem":" "*12}).status_code == 422

def test_model_evidence_ids_are_validated(client,monkeypatch):
    from llm import orchestrator
    from db.models import LLMResponse, RetrievedChunk
    import asyncio, json
    class Model:
        def get_provider_name(self): return "test"
        def get_model_name(self): return "test"
        async def generate(self, **kwargs):
            content = {"diagnosis":"Test","steps":[{"instruction":"Check the path","evidence_ids":["D1","invented"]}],
                       "citations":[{"title":"Invented source","url":"https://invalid.example"}]}
            return LLMResponse(content=json.dumps(content),model="test",provider="test")
    monkeypatch.setattr(orchestrator,"get_provider",lambda name:Model())
    chunk=RetrievedChunk(chunk_id="source",content="Check the path in the IDE",source="course manual",title="Setup",score=1,retrieval_method="sparse")
    result=asyncio.run(orchestrator.generate_resolution("id","question",None,None,None,[chunk],[]))
    assert result.steps[0].evidence_ids==["D1"]
    assert result.citations[0].relevant_text==chunk.content and result.citations[0].url==""


@pytest.mark.parametrize("mode,expected", [
    ("full", ["docs","cases"]), ("rag_only", ["docs"]),
    ("cbr_only", ["cases"]), ("llm_only", []),
])
def test_evaluation_modes(client, monkeypatch, mode, expected):
    from api import lab_diagnosis
    from cbr import retriever as cases
    from rag import retriever as docs
    from llm import orchestrator
    from db.models import LLMResponse

    called = []
    class Model:
        def get_provider_name(self): return "test"
        def get_model_name(self): return "fixture"
        async def generate(self, **kwargs):
            assert (kwargs["system_prompt"] == orchestrator.BASELINE_PROMPT) == (mode == "llm_only")
            return LLMResponse(content='{"diagnosis":"Fixture","steps":[]}', model="fixture", provider="test")

    monkeypatch.setattr(get_settings(), "openrouter_api_key", "fixture")
    monkeypatch.setattr(lab_diagnosis, "get_provider", lambda name: Model())
    monkeypatch.setattr(orchestrator, "get_provider", lambda name: Model())
    monkeypatch.setattr(docs, "retrieve_hybrid", lambda *args: called.append("docs") or [])
    monkeypatch.setattr(cases, "retrieve_similar_cases", lambda *args: called.append("cases") or [])
    res = client.post(f"/api/lab/evaluate?mode={mode}&provider=openrouter", headers=TA, json={"problem":ERROR})
    assert res.status_code == 200, res.text
    assert res.json()["elapsed_ms"] >= 0 and called == expected
    assert not client.get("/api/issues",headers=OWNER).json()


def test_offline_comparison_and_case_catalog(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "openrouter_api_key", "")
    response = client.post("/api/lab/evaluate?mode=full&provider=openrouter", headers=TA, json={"problem":ERROR})
    assert response.status_code == 503
    assert len(client.get("/api/lab/references").json()) == 55
    assert client.get("/api/lab/fixes").json() == []


