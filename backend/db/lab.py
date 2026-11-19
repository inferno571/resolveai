"""Durable storage for one lab. An issue link is a read-only share capability."""
import hashlib
import json
import secrets
from contextlib import closing, contextmanager
from uuid import uuid4

from fastapi import HTTPException
from db.database import get_connection

LAB_SCHEMA = """
CREATE TABLE IF NOT EXISTS lab_settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lab_work (
    issue_id TEXT PRIMARY KEY REFERENCES queries(id), owner TEXT NOT NULL,
    title TEXT NOT NULL, version TEXT NOT NULL, guide TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'suggested', resolution TEXT NOT NULL,
    activity TEXT NOT NULL DEFAULT '[]', followup TEXT NOT NULL DEFAULT '{}',
    solution TEXT NOT NULL DEFAULT '', case_id TEXT UNIQUE REFERENCES cases(id),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS lab_work_owner ON lab_work(owner, updated_at);
CREATE INDEX IF NOT EXISTS lab_work_status ON lab_work(status, updated_at);
"""

@contextmanager
def transaction():
    with closing(get_connection()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        yield conn

def init_lab():
    with closing(get_connection()) as conn:
        conn.executescript(LAB_SCHEMA)
        conn.execute("INSERT OR IGNORE INTO lab_settings VALUES ('ta_key', ?)", (secrets.token_urlsafe(24),))
        conn.commit()

def ta_key():
    from config import get_settings
    if get_settings().lab_ta_key:
        return get_settings().lab_ta_key
    with closing(get_connection()) as conn:
        return conn.execute("SELECT value FROM lab_settings WHERE name='ta_key'").fetchone()[0]

def owner_hash(token):
    if not token or len(token) < 24 or len(token) > 150:
        raise HTTPException(401, "Open the issue from the browser that created it.")
    return hashlib.sha256(token.encode()).hexdigest()

def add_issue(request, response, owner, guide):
    title = next(line.strip() for line in request.problem.splitlines() if line.strip())[:180]
    with transaction() as conn:
        conn.execute("""INSERT INTO queries
            (id, problem_text, error_log, tool, os, llm_provider, response, rag_results, cbr_results)
            VALUES (?,?,?,?,?,?,?,?,?)""", (response.query_id, request.problem, request.error_log or '',
            request.tool or '', request.operating_system or '', response.llm_provider_used, response.diagnosis,
            json.dumps([c.model_dump() for c in response.citations]), json.dumps([c.case.id for c in response.similar_cases])))
        conn.execute("""INSERT INTO lab_work(issue_id, owner, title, version, guide, resolution)
            VALUES (?,?,?,?,?,?)""", (response.query_id, owner, title, request.version or '', guide, response.model_dump_json()))

def fetch_issue(conn, issue_id):
    row = conn.execute("""SELECT w.*, q.problem_text, q.error_log, q.tool, q.os, q.created_at
        FROM lab_work w JOIN queries q ON w.issue_id=q.id WHERE issue_id=?""", (issue_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Issue not found.")
    return row

def read_issue(issue_id, owner=''):
    with closing(get_connection()) as conn:
        try:
            row = dict(fetch_issue(conn, issue_id))
        except HTTPException:
            old = conn.execute("SELECT * FROM queries WHERE id=?", (issue_id,)).fetchone()
            if not old:
                raise
            return dict(issue_id=issue_id, title=old['problem_text'][:180], problem_text=old['problem_text'],
                        tool=old['tool'], os=old['os'], error_log=old['error_log'], created_at=old['created_at'],
                        status='archived', editable=False, activity=[], followup={}, guide='', solution='', version='',
                        resolution=dict(diagnosis=old['response'], steps=[], citations=[], warnings=[], similar_cases=[], llm_provider_used=old['llm_provider']))
    stored_owner = row.pop('owner')
    row['editable'] = bool(owner) and secrets.compare_digest(stored_owner, owner)
    for key in ('resolution','activity','followup'):
        row[key] = json.loads(row[key])
    return row

def summaries(owner=None):
    clause = "owner=?" if owner else "status IN ('needs_ta','worked')"
    with closing(get_connection()) as conn:
        return [dict(row) for row in conn.execute(f"""SELECT issue_id, title, status, tool, os, updated_at
            FROM lab_work JOIN queries ON issue_id=queries.id WHERE {clause}
            ORDER BY updated_at DESC, lab_work.rowid DESC""", (owner,) if owner else ())]

def record_action(issue_id, owner, action, text='', followup=None):
    with transaction() as conn:
        row = fetch_issue(conn, issue_id)
        if not secrets.compare_digest(owner, row['owner']):
            raise HTTPException(403, "Only the issue owner can change its progress.")
        if row['status'] == 'approved':
            raise HTTPException(409, "This issue already has an approved fix.")
        activity = json.loads(row['activity'])
        status = {'worked':'worked', 'escalate':'needs_ta'}.get(action, row['status'])
        if action in ('worked','escalate') and status == row['status']:
            return
        progress = json.loads(row['followup'])
        if followup is not None:
            if row['guide'] != 'interpreter':
                raise HTTPException(409, "This issue has no interpreter check.")
            progress = followup
        event = dict(action=action, text=text, at=conn.execute("SELECT CURRENT_TIMESTAMP").fetchone()[0])
        if activity and activity[-1]['action'] == action and activity[-1]['text'] == text:
            return
        activity.append(event)
        conn.execute("""UPDATE lab_work SET activity=?, followup=?, status=?, updated_at=CURRENT_TIMESTAMP
            WHERE issue_id=?""", (json.dumps(activity), json.dumps(progress), status, issue_id))

def publish(issue_id, title, solution):
    with transaction() as conn:
        row = fetch_issue(conn, issue_id)
        if row['case_id']:
            return row['case_id']
        if row['status'] not in ('needs_ta','worked'):
            raise HTTPException(409, "The student must submit the issue for review or confirm the fix first.")
        case_id = str(uuid4())
        conn.execute("""INSERT INTO cases(id, problem, tool, operating_system, version, verified_solution,
            verification_status, outcome) VALUES(?,?,?,?,?,?,'verified','solved')""",
            (case_id,title,row['tool'],row['os'],row['version'],solution))
        conn.execute("""UPDATE lab_work SET status='approved', case_id=?, solution=?, updated_at=CURRENT_TIMESTAMP
            WHERE issue_id=?""", (case_id,solution,issue_id))
        return case_id

def reference_cases():
    with closing(get_connection()) as conn:
        rows = conn.execute("""SELECT c.id,c.problem AS title,c.tool,c.operating_system AS os,c.version,
            c.verified_solution AS solution,c.error_code,c.source_url FROM cases c
            LEFT JOIN lab_work w ON w.case_id=c.id
            WHERE w.case_id IS NULL AND c.verification_status='verified' ORDER BY c.problem""")
        return [dict(row) for row in rows]

def fixes(for_matching=False):
    with closing(get_connection()) as conn:
        match_fields = ", q.problem_text, q.error_log" if for_matching else ""
        return [dict(row) for row in conn.execute(f"""SELECT c.id, c.problem AS title, c.verified_solution AS solution,
            c.tool, c.operating_system AS os, c.version, w.guide, c.created_at {match_fields}
            FROM cases c JOIN lab_work w ON w.case_id=c.id JOIN queries q ON q.id=w.issue_id
            WHERE w.status='approved' ORDER BY c.created_at DESC, c.rowid DESC""")]

