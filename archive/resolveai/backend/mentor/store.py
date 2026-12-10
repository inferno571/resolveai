"""Assignment packs and immutable evidence snapshots for Case Learning Replay."""
import json
from contextlib import closing
from pathlib import Path
from hashlib import sha256
from fastapi import HTTPException
from db.database import get_connection
from db.models import CaseRead
from rag.ingestion import ingest_text

PACK = Path(__file__).resolve().parents[1] / 'data' / 'sample_assignments.json'
SCHEMA = '''
CREATE TABLE IF NOT EXISTS mentor_assignments (id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mentor_sections (
 doc_id TEXT PRIMARY KEY REFERENCES documents(id), assignment_id TEXT NOT NULL REFERENCES mentor_assignments(id),
 section_id TEXT NOT NULL, hint TEXT NOT NULL, expected TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mentor_cases (
 id TEXT PRIMARY KEY, assignment_id TEXT NOT NULL REFERENCES mentor_assignments(id),
 data TEXT NOT NULL, provenance TEXT NOT NULL, source_issue_id TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS mentor_runs (
 issue_id TEXT PRIMARY KEY REFERENCES lab_work(issue_id), assignment_id TEXT NOT NULL REFERENCES mentor_assignments(id),
 request TEXT NOT NULL, trace TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS mentor_case_assignment ON mentor_cases(assignment_id);
CREATE TABLE IF NOT EXISTS evaluation_runs (
 id TEXT PRIMARY KEY, data TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
'''

def init_mentor():
    with closing(get_connection()) as conn:
        conn.executescript(SCHEMA)
    for assignment in json.loads(PACK.read_text()):
        with closing(get_connection()) as conn, conn:
            conn.execute('INSERT OR IGNORE INTO mentor_assignments VALUES (?,?)',(assignment['id'],json.dumps(assignment)))
        # Import exactly the version persisted in SQLite so startup cannot silently change a course.
        saved = get_assignment(assignment['id'])
        for section in saved['sections']:
            doc_id = f"assignment-{saved['id']}-{saved['version']}-{section['id']}"
            ingest_text(section['text'],title=f"{saved['title']} / {section['title']}",
                source=f"Sample course · Week {saved['week']} · {saved['version']}",doc_id=doc_id)
            with closing(get_connection()) as conn, conn:
                conn.execute('INSERT OR IGNORE INTO mentor_sections VALUES (?,?,?,?,?)',
                    (doc_id,saved['id'],section['id'],section['hint'],section['expected']))
        with closing(get_connection()) as conn, conn:
            for i, case in enumerate(saved['cases']):
                case_id=f"sample-{saved['id']}-{i+1}"
                record=CaseRead(id=case_id,created_at='2026-11-21T00:00:00',verification_status='verified',
                    tool=saved['tool'],outcome='sample exercise',**case)
                conn.execute('INSERT OR IGNORE INTO mentor_cases VALUES (?,?,?,?,NULL)',
                    (case_id,saved['id'],record.model_dump_json(),'sample'))

def assignments():
    with closing(get_connection()) as conn:
        return sorted([json.loads(r[0]) for r in conn.execute('SELECT data FROM mentor_assignments')],key=lambda a:a['week'])

def get_assignment(assignment_id):
    with closing(get_connection()) as conn:
        row=conn.execute('SELECT data FROM mentor_assignments WHERE id=?',(assignment_id,)).fetchone()
    if not row:
        raise HTTPException(404,'Assignment not found.')
    return json.loads(row[0])

def section_records(assignment_id):
    with closing(get_connection()) as conn:
        return [dict(r) for r in conn.execute('SELECT * FROM mentor_sections WHERE assignment_id=?',(assignment_id,))]

def case_records(assignment_id):
    with closing(get_connection()) as conn:
        return [dict(r) for r in conn.execute('SELECT * FROM mentor_cases WHERE assignment_id=? ORDER BY id',(assignment_id,))]

def fingerprint(assignment_id):
    payload={'assignment':get_assignment(assignment_id),'cases':case_records(assignment_id)}
    return sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:16]

def read_run(issue_id):
    with closing(get_connection()) as conn:
        row=conn.execute('SELECT * FROM mentor_runs WHERE issue_id=?',(issue_id,)).fetchone()
    if not row:
        raise HTTPException(404,'Assignment session not found.')
    result=dict(row)
    for key in ('request','trace'):
        result[key]=json.loads(result[key])
    return result

def retain_approved(conn, issue_id, case_id):
    """Called inside the same TA publication transaction; no duplicate case memory."""
    run=conn.execute('SELECT assignment_id FROM mentor_runs WHERE issue_id=?',(issue_id,)).fetchone()
    if run:
        case=CaseRead(**dict(conn.execute('SELECT * FROM cases WHERE id=?',(case_id,)).fetchone()))
        conn.execute('INSERT OR IGNORE INTO mentor_cases VALUES (?,?,?,?,?)',
            (case_id,run['assignment_id'],case.model_dump_json(),'ta_reviewed',issue_id))
