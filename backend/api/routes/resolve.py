"""Provider-backed troubleshooting and backwards-compatible resolution endpoint."""
from uuid import uuid4
from fastapi import APIRouter, Header, HTTPException
from api.lab_diagnosis import environment, model_answer
from api.routes.lab import Mode, Provider
from db import lab
from db.models import ResolveRequest, ResolveResponse

router = APIRouter()

@router.post("/resolve", response_model=ResolveResponse)
async def resolve_issue(request: ResolveRequest, provider: Provider | None = None, mode: Mode = "full", x_lab_owner: str = Header(default="")):
    request, guide = environment(request)
    if not request.problem.strip():
        raise HTTPException(422, "Enter the error you want to diagnose.")
    try:
        result = await model_answer(request, mode, provider)
    except ConnectionError as exc:
        raise HTTPException(503, str(exc)) from exc
    lab.add_issue(request,result,lab.owner_hash(x_lab_owner or str(uuid4())),guide['id'] if guide else "")
    return result
