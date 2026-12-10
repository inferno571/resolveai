"""Scoped retrieval with inspectable field scores and an explicit lexical fallback."""
import json
import re
import time
from db.models import CaseRead, CaseSimilarityResult
from cbr.entity_extractor import extract_entities
from cbr.similarity import compute_case_similarity, compute_lexical_similarity
from config import get_settings
from rag.retriever import retrieve_hybrid
from mentor import store

from cbr.matching import terms, overlap, compatible

def retrieve(assignment_id, problem, attempt='', os_name=''):
    start=time.perf_counter()
    sections=store.section_records(assignment_id)
    doc_ids=[r['doc_id'] for r in sections]
    # The question controls relevance; an unrelated pasted attempt must not override it.
    chunks=retrieve_hybrid(problem+' '+attempt,allowed_doc_ids=doc_ids)
    chunks=[c for c in chunks if overlap(problem,c.title+' '+c.content)>=0.18 and len(terms(problem)&terms(c.content))>=2]
    records=store.case_records(assignment_id)
    tool=store.get_assignment(assignment_id)['tool']
    entities=extract_entities(problem+' '+attempt+' '+tool+' '+os_name)
    ranked=[]
    semantic=get_settings().dense_retrieval_enabled
    for row in records:
        case=CaseRead(**json.loads(row['data']))
        if not compatible(problem+' '+attempt,case,os_name):
            continue
        lexical=overlap(problem,case.problem+' '+case.error_code+' '+case.symptoms)
        if lexical<0.22 or len(terms(problem)&terms(case.problem+' '+case.error_code+' '+case.symptoms))<2:
            continue
        method='Lexical field scoring'
        if semantic:
            try:
                result=compute_case_similarity(problem,attempt,entities,case)
                method='Semantic field scoring'
            except Exception:
                semantic=False
        if not semantic:
            result=compute_lexical_similarity(problem,attempt,entities,case)
        if result.total_score<0.1:
            continue
        ranked.append((result,row,method))
    ranked.sort(key=lambda r:(r[0].total_score,r[1]['provenance']=='ta_reviewed'),reverse=True)
    ranked=ranked[:3]
    trace={'assignment_id':assignment_id,'corpus_version':store.fingerprint(assignment_id),'elapsed_ms':round((time.perf_counter()-start)*1000),
        'documents':[dict(id=f'D{i}',chunk_id=c.chunk_id,title=c.title,text=c.content,score=c.score,method=c.retrieval_method) for i,c in enumerate(chunks,1)],
        'cases':[dict(id=f'C{i}',case_id=r.case.id,title=r.case.problem,solution=r.case.verified_solution,score=r.total_score,
                    components=r.component_scores,reason=r.match_explanation,method=m,provenance=row['provenance'],source_issue_id=row['source_issue_id'])
                  for i,(r,row,m) in enumerate(ranked,1)],
        'weights':get_settings().cbr_weights,
        'scope':'Only the selected assignment and its sample or TA-reviewed cases.',
        'evidence_state':'available' if chunks or ranked else 'insufficient'}
    return chunks,[r for r,_,_ in ranked],trace
