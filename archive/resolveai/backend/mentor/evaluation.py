"""Append-only experimental runs, including failures and full evidence."""
import json
from uuid import uuid4
from contextlib import closing
from hashlib import sha256
from db.database import get_connection
from config import get_settings

def record_run(request,mode,provider,elapsed_ms,response=None,error=None):
    settings=get_settings()
    with closing(get_connection()) as conn, conn:
        corpus=[tuple(r) for r in conn.execute('SELECT id,content FROM document_chunks ORDER BY id')]
        cases=[tuple(r) for r in conn.execute('SELECT id,problem,verified_solution FROM cases ORDER BY id')]
        run={'id':str(uuid4()),'request':request.model_dump(),'mode':mode,'provider':provider,
            'configured_model':settings.openrouter_model if provider=='openrouter' else settings.ollama_model,
            'dense_enabled':settings.dense_retrieval_enabled,'embedding_model':settings.embedding_model,
            'weights':settings.cbr_weights,'prompt_version':'source-quotes-v2',
            'corpus_version':sha256(json.dumps([corpus,cases]).encode()).hexdigest()[:16],
            'elapsed_ms':elapsed_ms,'response':response.model_dump() if response else None,'error':error,'grades':{}}
        conn.execute('INSERT INTO evaluation_runs(id,data) VALUES (?,?)',(run['id'],json.dumps(run)))
    return run

def runs():
    with closing(get_connection()) as conn:
        return [dict(json.loads(r['data']),created_at=r['created_at']) for r in conn.execute('SELECT * FROM evaluation_runs ORDER BY rowid DESC LIMIT 1000')]

def grade(run_id,fix,evidence):
    from fastapi import HTTPException
    with closing(get_connection()) as conn, conn:
        row=conn.execute('SELECT data FROM evaluation_runs WHERE id=?',(run_id,)).fetchone()
        if not row:
            raise HTTPException(404,'Evaluation run not found.')
        data=json.loads(row[0]);data['grades']={'fix':fix,'evidence':evidence}
        conn.execute('UPDATE evaluation_runs SET data=? WHERE id=?',(json.dumps(data),run_id))
    return data['grades']
