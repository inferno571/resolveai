"""Assignment-aware practice help. This is not an exam lockdown service."""
from uuid import uuid4
from fastapi import APIRouter, Header
from pydantic import Field, field_validator
from starlette.concurrency import run_in_threadpool
from db.models import ResolveRequest, ResolveResponse, ResolutionStep, Citation
from db import lab
from config import get_settings
from llm.orchestrator import generate_resolution
from mentor import store
from mentor.retrieval import retrieve

router=APIRouter()

class MentorQuestion(ResolveRequest):
    assignment_id: str = Field(min_length=1,max_length=100)
    attempt: str = Field(default='',max_length=5000)
    use_model: bool = False

    @field_validator('problem')
    @classmethod
    def substantive_problem(cls,value):
        if len(value.strip())<10:
            raise ValueError('Describe your question in at least 10 non-whitespace characters.')
        return value.strip()

@router.get('/mentor/assignments')
def catalog():
    return [{k:v for k,v in a.items() if k!='cases'} for a in store.assignments()]

def reference_response(query_id, chunks, cases, sections):
    citations=[Citation(id=f'D{i}',source=c.source,title=c.title,relevant_text=c.content,url=c.url) for i,c in enumerate(chunks,1)]
    citations += [Citation(id=f'C{i}',source='Past lab case',title=r.case.problem,relevant_text=r.case.verified_solution) for i,r in enumerate(cases,1)]
    lookup={s['doc_id']:s for s in sections}
    steps=[ResolutionStep(step_number=i,instruction=lookup.get(c.doc_id,{}).get('hint','Read this matching assignment passage.'),expected=lookup.get(c.doc_id,{}).get('expected','Check how this requirement applies to your attempt.'),evidence_ids=[f'D{i}']) for i,c in enumerate(chunks,1)]
    for i,r in enumerate(cases,1):
        steps.append(ResolutionStep(step_number=len(steps)+1,instruction=f'Compare your symptoms with this recorded case: {r.case.problem}. Only try its recorded solution if the same cause is confirmed.',
            expected='Reproduce the check in your environment before treating this case as a fix.',evidence_ids=[f'C{i}']))
    return ResolveResponse(query_id=query_id,diagnosis=('These source passages and past cases may help. Reference mode uses preset hints and source excerpts; it does not generate a new answer.' if citations else
        'There is not enough matching evidence in this assignment. Describe your attempt more specifically, choose another assignment, or ask a TA.'),
        confidence='low',steps=steps,citations=citations,similar_cases=cases,llm_provider_used='Reference guidance (no LLM)',
        warnings=['Demonstration assignments and sample cases are not college-approved material.'])

@router.post('/mentor/ask',status_code=201)
async def ask(body: MentorQuestion,x_lab_owner: str=Header(default='')):
    owner=lab.owner_hash(x_lab_owner)
    assignment=store.get_assignment(body.assignment_id)
    chunks,cases,trace=await run_in_threadpool(retrieve,body.assignment_id,body.problem,body.attempt,body.operating_system or '')
    query_id=str(uuid4())
    response=reference_response(query_id,chunks,cases,store.section_records(body.assignment_id))
    if body.use_model and (chunks or cases):
        settings=get_settings()
        try:
            if settings.llm_provider=='openrouter' and not settings.openrouter_api_key:
                raise ConnectionError('OpenRouter is not configured. Ask the presenter to set the backend API key.')
            response=await generate_resolution(query_id,body.problem,body.attempt,assignment['tool'],body.operating_system,chunks,cases,
                provider_name=settings.llm_provider,task_context=f"Practice help for {assignment['title']}. Give a conceptual hint followed by a diagnostic check. Explain how the assignment and cases contribute. These are demonstration sources, not official college material.")
        except Exception as exc:
            trace['model_error']=str(exc) if isinstance(exc,ConnectionError) else 'The model response was unavailable or invalid.'
            response.warnings.append(trace['model_error']+' Showing reference guidance instead.')
    trace['answer_mode']='reference' if response.llm_provider_used.startswith('Reference') else ('abstained' if not response.steps else 'model')
    trace['model_requested']=body.use_model
    response.retrieval_metadata['mentor_assignment']=body.assignment_id
    response.retrieval_metadata['evidence_state']=trace['evidence_state']
    # Use the same durable issue / review / retention workflow as ordinary diagnoses.
    request=body.model_copy(update={'tool':assignment['tool'],'error_log':body.attempt or body.error_log})
    lab.add_issue(request,response,owner,'',mentor_run={
        'assignment_id':body.assignment_id,'request':body.model_dump(),'trace':trace})
    return session(query_id,x_lab_owner)

@router.get('/mentor/sessions/{issue_id}')
def session(issue_id: str,x_lab_owner: str=Header(default='')):
    run=store.read_run(issue_id)
    issue=lab.read_issue(issue_id,lab.owner_hash(x_lab_owner) if x_lab_owner else '')
    a=store.get_assignment(run['assignment_id'])
    return {'issue':issue,'assignment':{k:v for k,v in a.items() if k!='cases'},'trace':run['trace'],'request':run['request']}

@router.post('/mentor/sessions/{issue_id}/replay')
async def replay(issue_id: str):
    run=store.read_run(issue_id)
    q=run['request']
    _,_,now=await run_in_threadpool(retrieve,run['assignment_id'],q['problem'],q.get('attempt',''),q.get('operating_system') or '')
    before={c['case_id'] for c in run['trace']['cases']}
    added=[c for c in now['cases'] if c['case_id'] not in before]
    return {'before':run['trace'],'now':now,'added_cases':added,
        'explanation':'The saved evidence is unchanged. This replay retrieves the same question from the current case memory; it does not regenerate an answer or measure answer accuracy.'}
