import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { BookOpen, FlaskConical, History, Layers, ShieldCheck, Download, Sparkles } from 'lucide-react'
import { mentorApi, useData, downloadJSON, type Assignment, type MentorSession, type EvidenceCase, type EvidenceTrace, type Replay } from '../api'
import { Code, State } from '../ui'

function CaseCard({ item, weights }: { item: EvidenceCase; weights: Record<string, number> }) {
  return <article className={'casecard ' + (item.provenance === 'ta_reviewed' ? 'reviewedcase' : '')}>
    <div className="between"><span className="eyebrow">{item.provenance === 'ta_reviewed' ? 'TA-reviewed lab experience' : 'Illustrative sample case'}</span><code>{item.id}</code></div>
    <h3>{item.title}</h3><p className="prewrap">{item.solution}</p>
    <details className="scorecard"><summary>Why this case matched · score {item.score.toFixed(3)}</summary>
      <p>{item.method}. Ranking score, not probability of correctness.</p>
      {Object.entries(item.components).map(([key, value]) => <div className="scoreline" key={key}>
        <span>{key}</span><meter min="0" max="1" value={Math.max(0, value)} aria-label={key + ' similarity'} />
        <code>{value.toFixed(2)} × {weights[key]?.toFixed(2)}</code>
      </div>)}<p>{item.reason}</p>
    </details>
  </article>
}
function Evidence({ trace }: { trace: EvidenceTrace }) {
  const [view, setView] = useState('Combined')
  return <section className="panel stack evidenceworkbench">
    <div className="between"><div className="panelhead"><Layers /><h2>Why this answer?</h2></div><span className="eyebrow">Evidence workbench</span></div>
    <p>Inspect the two kinds of knowledge behind this session. Switching views changes the evidence shown; it does not rerun the model.</p>
    <div className="tabs" aria-label="Evidence views">{['Assignment only', 'Cases only', 'Combined'].map(v => <button key={v} aria-pressed={view === v} onClick={() => setView(v)}>{v}</button>)}</div>
    <div className={'evidencecolumns ' + (view !== 'Combined' ? 'single' : '')}>
      {view !== 'Cases only' && <div className="stack"><h3><BookOpen size={17} /> RAG · what the assignment says</h3>
        {trace.documents.length ? trace.documents.map(d => <article className="source" key={d.chunk_id}>
          <small>{d.id} · {d.method} retrieval</small><strong>{d.title}</strong><blockquote>{d.text}</blockquote>
        </article>) : <p className="notice">No sufficiently matching assignment passage was found.</p>}
      </div>}
      {view !== 'Assignment only' && <div className="stack"><h3><History size={17} /> CBR · what helped before</h3>
        {trace.cases.length ? trace.cases.map(c => <CaseCard key={c.case_id} item={c} weights={trace.weights} />) : <p className="notice">No matching case yet. A TA-reviewed fix can become future experience.</p>}
      </div>}
    </div>
    <small>{trace.scope} Corpus {trace.corpus_version} · Retrieval {trace.elapsed_ms} ms</small>
  </section>
}
function LearningReplay({ session }: { session: MentorSession }) {
  const [result, setResult] = useState<Replay>(), [busy, setBusy] = useState(false), [error, setError] = useState('')
  async function replay() {
    setBusy(true); setError('')
    try { setResult(await mentorApi.replay(session.issue.issue_id)) } catch(e) { setError((e as Error).message) } finally { setBusy(false) }
  }
  return <section className="panel stack replaypanel">
    <div className="panelhead"><History /><h2>Case Learning Replay</h2></div>
    <p>Was a fix approved since this question was asked? Compare the original evidence with what the next student can retrieve now.</p>
    <div className="replaysteps"><span>Retrieve</span><span>Reuse</span><span>TA revises</span><span>Retain</span></div>
    <div className="outcomes"><button className="primary" disabled={busy} onClick={replay}>{busy ? 'Checking case memory…' : 'Replay with current case memory'}</button>
    <Link className="secondary" to={'/resolve/' + session.issue.issue_id}>Record attempt / ask a TA</Link></div>
    {error && <p className="error" role="alert">{error}</p>}
    {result && <><div className="replaystats"><div><strong>{result.before.cases.length}</strong><span>Cases in saved evidence</span></div><div><strong>{result.now.cases.length}</strong><span>Cases retrieved now</span></div><div><strong>{result.added_cases.length}</strong><span>Newly retrieved cases</span></div></div>
      {result.added_cases.length ? result.added_cases.map(c => <CaseCard key={c.case_id} item={c} weights={result.now.weights}/>) : <p className="notice">No new matching case appears in the current top results. Approve a relevant fix from the TA desk, then replay this question.</p>}
      <p>{result.explanation}</p><small>Before {result.before.corpus_version} · Now {result.now.corpus_version}. More cases alone does not prove a better answer.</small>
      <button className="secondary" onClick={() => downloadJSON('resolveai-learning-replay.json', result)}><Download size={15}/>Export replay evidence</button>
    </>}
  </section>
}
function Result({ session }: { session: MentorSession }) {
  const res = session.issue.resolution
  return <div className="stack">
    <section className="panel stack mentoranswer">
      <div className="between"><h2>{session.trace.answer_mode === 'model' ? 'AI explanation · verify before use' : session.trace.answer_mode === 'abstained' ? 'More evidence needed' : 'Reference guidance'}</h2><span className="tag">Week {session.assignment.week}</span></div>
      <p className="questionquote">{session.request.problem}</p><p>{res.diagnosis}</p>
      {res.warnings.map((w, i) => <p key={i} className="notice">{w}</p>)}
      {res.steps.map(s => <div className="mentorstep" key={s.step_number}><h3>{s.instruction}</h3>{s.code && <Code value={s.code}/>}<p>{s.expected}</p><small>Evidence: {s.evidence_ids.join(', ') || 'No external source'}</small></div>)}
      <div className="between"><small>{res.llm_provider_used}</small><button className="secondary small" onClick={() => downloadJSON('resolveai-session-' + session.issue.issue_id + '.json', session)}><Download size={15}/>Export session</button></div>
    </section>
    <Evidence trace={session.trace}/><LearningReplay session={session}/>
  </div>
}
function Composer({ assignments, initial }: { assignments: Assignment[]; initial?: MentorSession }) {
  const navigate=useNavigate()
  const [search]=useSearchParams()
  const [selected,setSelected]=useState(initial?.assignment.id || search.get('assignment') || assignments[0]?.id || '')
  const assignment=assignments.find(a=>a.id===selected) || assignments[0]
  const [problem,setProblem]=useState(''), [attempt,setAttempt]=useState(''), [model,setModel]=useState(false), [busy,setBusy]=useState(false), [error,setError]=useState('')
  async function ask(e:React.FormEvent) {
    e.preventDefault();setBusy(true);setError('')
    try { const session=await mentorApi.ask(assignment.id,problem,attempt,model);navigate('/mentor/'+session.issue.issue_id) }
    catch(e){setError((e as Error).message)}finally{setBusy(false)}
  }
  return <div className="mentorlayout">
    <aside className="stack"><section className="panel stack assignmentmenu"><h2>Sample lab assignments</h2><p>Programming Lab · six weeks</p>
      {assignments.map(a=><button className="assignmentchoice" disabled={busy} aria-pressed={a.id===selected} key={a.id} onClick={()=>{if(initial)navigate('/mentor?assignment='+a.id);else {setSelected(a.id);setProblem('');setAttempt('')}}}><small>Week {a.week}</small><strong>{a.title}</strong></button>)}
    </section><div className="notice"><strong>Practice workspace</strong><p>These are demonstration assignments, not your college's official material. This is not an exam lockdown tool.</p></div></aside>
    <div className="stack">{initial && <Result session={initial}/>}<section className="panel stack"><div className="between"><span className="eyebrow">Week {assignment.week} · {assignment.version}</span><FlaskConical size={18}/></div><h2>{assignment.title}</h2><p>{assignment.objective}</p>
      <details className="assignmentbrief"><summary>Read the assignment brief and checks</summary><div className="stack">{assignment.sections.map(s=><article key={s.id}><h3>{s.title}</h3><p>{s.text}</p><p className="notice"><b>Check:</b> {s.expected}</p></article>)}</div></details>
      <form className="stack" onSubmit={ask}><label>Your question<textarea required minLength={10} maxLength={12000} value={problem} onChange={e=>setProblem(e.target.value)} placeholder="Explain where you are stuck…" disabled={busy}/></label>
        <div className="examplechips">{assignment.examples.map(q=><button type="button" key={q} disabled={busy} onClick={()=>setProblem(q)}>{q}</button>)}</div>
        <label>Your attempt or error output <span className="muted">(optional)</span><textarea rows={3} maxLength={5000} value={attempt} onChange={e=>setAttempt(e.target.value)} placeholder="What did you try, and what happened?" disabled={busy}/></label>
        <label className="checklabel"><input type="checkbox" checked={model} onChange={e=>setModel(e.target.checked)} disabled={busy}/><span><Sparkles size={15}/> Explain with the configured AI <small>Uses the backend provider. Without it, matching source passages still work.</small></span></label>
        {error&&<p className="error" role="alert">{error}</p>}<button className="primary" disabled={busy}>{busy?'Finding supporting evidence…':'Get assignment help'}</button>
        <small>Saved sessions use the same shareable issue links as Diagnose.</small>
      </form>
    </section></div>
  </div>
}
export function MentorPage() {
  const { id='' }=useParams()
  const data=useData(mentorApi.assignments)
  const session=useData(()=>id?mentorApi.session(id):Promise.resolve(null),id)
  if(!data.data || (id&&!session.data))return <State error={data.error || session.error} retry={()=>{data.retry();session.retry()}}/>
  return <><section className="intro"><div className="eyebrow"><ShieldCheck size={15}/> Evidence before answers</div><h1>Assignment mentor</h1><p>Connect the lab brief with past troubleshooting experience. Inspect the sources, record what works, and watch reviewed cases become reusable knowledge.</p></section><Composer key={id||'new'} assignments={data.data} initial={session.data||undefined}/></>
}
