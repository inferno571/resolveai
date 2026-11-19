"""Troubleshooting guides, reviewed fixes and retrieval-backed suggestions."""
import json
import logging
import re
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from starlette.concurrency import run_in_threadpool
from cbr.entity_extractor import extract_entities
from db import lab
from db.database import get_all_cases
from db.models import Citation, ResolutionStep, ResolveResponse
from config import get_settings
from llm.orchestrator import generate_resolution, get_provider

logger = logging.getLogger(__name__)

@lru_cache(maxsize=1)
def guides():
    return json.loads((Path(__file__).resolve().parents[1]/"data"/"lab_guides.json").read_text(encoding="utf8"))

def words(text):
    stop = {"the","and","for","not","with","that","from","this","when","does","error","running","python","git","pip","install","fails","failed","cannot","have","after"}
    return {w for w in re.findall(r"[a-z0-9_.-]{3,}", text.lower()) if w not in stop}

def match_text(query, title):
    a,b = words(query), words(title)
    if not a or not b:
        return 0
    return len(a & b) / (len(a)*len(b))**0.5

def environment(request):
    text = request.problem + "\n" + (request.error_log or "")
    entities = extract_entities(text)
    guide = next((g for g in guides() if any(p in text.lower() for p in g['patterns'])), None)
    tool = request.tool or (guide['tool'].lower() if guide else next(iter(entities.tools), ''))
    os_name = request.operating_system or next(iter(entities.os_indicators), '')
    return request.model_copy(update=dict(tool=tool,operating_system=os_name)), guide

def reference_answer(request, guide):
    result = ResolveResponse(query_id=str(uuid4()), diagnosis="", confidence="low", steps=[], citations=[],
                             similar_cases=[], llm_provider_used="Lab reference search")
    if guide:
        result.diagnosis = guide['diagnosis']
        result.confidence = "medium"
        for i, step in enumerate(guide['steps'], 1):
            key = f"G{i}"
            result.steps.append(ResolutionStep(step_number=i, evidence_ids=[key], **step))
            passage = step['evidence']
            result.citations.append(Citation(id=key,title=guide['title'],source="Lab guide",url=guide['url'],relevant_text=passage))
    else:
        text = request.problem + " " + (request.error_log or "")
        cases = [c for c in get_all_cases() if c.verification_status == 'verified']
        ranked = sorted(((match_text(text, c.problem+" "+c.error_code), c) for c in cases),key=lambda p:p[0],reverse=True)
        if ranked and ranked[0][0] >= 0.38:
            case = ranked[0][1]
            result.diagnosis = "A reference case describes a similar error. Check its environment before trying the recorded fix."
            result.steps.append(ResolutionStep(step_number=1,instruction=case.verified_solution,evidence_ids=['R1']))
            result.citations.append(Citation(id="R1", title=case.problem,source="Case reference",url=case.source_url,relevant_text=case.verified_solution))
        else:
            result.diagnosis = "There is too little evidence to identify a fix. Record the command that failed, its complete error, and your environment for a TA."
    return result

def add_approved(request, guide, result):
    text = request.problem + " " + (request.error_log or "")
    suitable = []
    module_pattern = r"""no module named ['"]([^'"]+)['"]"""
    module = re.search(module_pattern, text, re.I)
    for fix in lab.fixes(for_matching=True):
        previous = re.search(module_pattern, fix['problem_text'] + " " + fix['error_log'], re.I)
        if module and previous and module.group(1) != previous.group(1):
            continue
        if request.operating_system and fix['os'] and request.operating_system.lower() != fix['os'].lower():
            continue
        score = match_text(text, fix['title'])
        if (guide and fix['guide'] == guide['id']) or score >= 0.50:
            if request.version and fix['version'] and request.version.casefold() != fix['version'].casefold():
                continue
            suitable.append((score,fix))
    if suitable:
        fix = max(suitable, key=lambda item:item[0])[1]
        key = "L1"
        reason = "Same diagnostic guide" if guide and fix['guide'] == guide['id'] else "Similar error wording"
        detail = " · ".join(v for v in (reason,fix['tool'],fix['os'],fix['version']) if v)
        result.citations.insert(0,Citation(id=key,title=fix['title'],source="TA-approved lab fix",relevant_text=fix['solution'],url=""))
        result.steps.insert(0,ResolutionStep(step_number=1,instruction=fix['solution'],expected="Retry the original operation to confirm it works in your environment.",evidence_ids=[key]))
        for i,step in enumerate(result.steps,1):
            step.step_number=i
        result.retrieval_metadata.update(approved_fix=fix['id'], match_reason=detail)

async def model_answer(request, mode, provider=None):
    from llm.orchestrator import generate_llm_only
    name = provider or get_settings().llm_provider
    engine = get_provider(name)
    if name == "openrouter" and not get_settings().openrouter_api_key:
        raise ConnectionError("OpenRouter has no configured API key.")
    if name == "ollama" and not await engine.health_check():
        raise ConnectionError("The configured Ollama model is unavailable.")
    args = dict(query_id=str(uuid4()),problem=request.problem,error_log=request.error_log,
                tool=request.tool,operating_system=request.operating_system,provider_name=name)
    if mode == "llm_only":
        return await generate_llm_only(**args)
    chunks, cases = [], []
    if mode in ("rag_only","full"):
        from rag.retriever import retrieve_hybrid
        chunks = await run_in_threadpool(retrieve_hybrid, request.problem+" "+(request.error_log or ""))
    if mode in ("cbr_only","full"):
        from cbr.retriever import retrieve_similar_cases
        entities = extract_entities(" ".join(filter(None,(request.problem,request.error_log,request.tool,request.operating_system,request.version))))
        cases = await run_in_threadpool(retrieve_similar_cases, request.problem,request.error_log or "",entities,request.tool,request.operating_system)
    return await generate_resolution(**args, rag_chunks=chunks, similar_cases=cases)

async def diagnose(request):
    request, guide = environment(request)
    if guide:
        result = reference_answer(request,guide)
    else:
        try:
            result = await model_answer(request, "full")
        except Exception as exc:
            logger.info("Using reference search (%s)", type(exc).__name__)
            result = reference_answer(request,None)
    add_approved(request,guide,result)
    return request, guide['id'] if guide else "", result

