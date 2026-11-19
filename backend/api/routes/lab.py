import ntpath
import posixpath
import secrets
import time
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict

from api.lab_diagnosis import diagnose, environment, guides, model_answer
from db import lab
from db.models import ResolveRequest
from db.database import count_cases

router = APIRouter()
Mode = Literal["full","rag_only","cbr_only","llm_only"]
Provider = Literal["openrouter","ollama"]

def require_ta(x_ta_key: str = Header(default="")):
    if not secrets.compare_digest(x_ta_key.encode(), lab.ta_key().encode()):
        raise HTTPException(403,"Enter the TA key for this workspace.")

class TextInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

class Action(TextInput):
    action: Literal["worked","escalate","note"]
    text: str = Field(default="",max_length=5000)

class Paths(TextInput):
    ide: str = Field(min_length=2,max_length=800)
    terminal: str = Field(min_length=2,max_length=800)

class Approval(TextInput):
    title: str = Field(min_length=5,max_length=180)
    solution: str = Field(min_length=10,max_length=6000)

@router.get("/lab/overview")
def overview():
    return {"guides":len(guides()), "cases":count_cases(), "approved":len(lab.fixes())}

@router.get("/lab/guides")
def list_guides():
    return guides()

@router.get("/lab/references")
def references():
    return lab.reference_cases()

@router.get("/lab/fixes")
def approved_fixes():
    return lab.fixes()

@router.post("/issues", status_code=201)
async def new_issue(body: ResolveRequest, x_lab_owner: str = Header(default="")):
    owner = lab.owner_hash(x_lab_owner)
    if len(body.problem.strip()) < 10 or len(body.problem)>12000 or len(body.error_log or "")>20000:
        raise HTTPException(422,"Enter between 10 and 12,000 characters for the error.")
    request, guide, result = await diagnose(body)
    lab.add_issue(request,result,owner,guide)
    return lab.read_issue(result.query_id,owner)

@router.get("/issues")
def mine(x_lab_owner: str = Header(default="")):
    return lab.summaries(lab.owner_hash(x_lab_owner))

@router.get("/issues/{issue_id}")
def issue(issue_id: str, x_lab_owner: str = Header(default="")):
    return lab.read_issue(issue_id,lab.owner_hash(x_lab_owner) if x_lab_owner else "")

@router.post("/issues/{issue_id}/actions")
def change(issue_id: str, body: Action, x_lab_owner: str = Header(default="")):
    owner = lab.owner_hash(x_lab_owner)
    if body.action == "note" and not body.text:
        raise HTTPException(422,"Enter the output or step you tried.")
    lab.record_action(issue_id,owner,body.action,body.text)
    return lab.read_issue(issue_id,owner)

@router.post("/issues/{issue_id}/interpreter")
def compare(issue_id: str, body: Paths, x_lab_owner: str = Header(default="")):
    owner = lab.owner_hash(x_lab_owner)
    def normalize(value):
        value = value.strip().strip('"').strip("'")
        if ntpath.splitdrive(value)[0] and ntpath.isabs(value):
            return ntpath.normcase(ntpath.normpath(value))
        if posixpath.isabs(value):
            return posixpath.normpath(value)
        raise HTTPException(422,"Paste the full executable path printed by each check.")
    same = normalize(body.ide) == normalize(body.terminal)
    result = dict(ide=body.ide,terminal=body.terminal,same=same,
        advice=("Both checks report the same path. Use that interpreter’s python -m pip show command to check whether the missing package is installed, then retry the import."
                if same else "The paths differ. In the IDE’s interpreter or notebook kernel picker, select the terminal interpreter shown below. Restart the session and retry the import."))
    lab.record_action(issue_id,owner,"check",f"IDE: {body.ide}\nTerminal: {body.terminal}\n{result['advice']}",result)
    return lab.read_issue(issue_id,owner)

@router.get("/lab/review",dependencies=[Depends(require_ta)])
def queue():
    return lab.summaries()

@router.post("/lab/review/{issue_id}",dependencies=[Depends(require_ta)])
def approve(issue_id: str, body: Approval):
    return {"case_id": lab.publish(issue_id,body.title,body.solution)}

@router.post("/lab/evaluate",dependencies=[Depends(require_ta)])
async def evaluate(body: ResolveRequest, mode: Mode, provider: Provider):
    start=time.monotonic()
    request,_=environment(body)
    try:
        result=await model_answer(request,mode,provider)
    except Exception as exc:
        raise HTTPException(503, str(exc) if isinstance(exc,ConnectionError) else "The model or retrieval service is unavailable. Check its backend configuration.") from exc
    return {"response":result,"elapsed_ms":round((time.monotonic()-start)*1000)}

