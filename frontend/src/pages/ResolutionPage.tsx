import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  ChevronDown,
  ClipboardList,
  Link2,
  MessageSquare,
  ShieldCheck,
} from 'lucide-react'
import { api, taKey, useData, type Issue } from '../api'
import { Code, SourceLink, State, Status } from '../ui'

const actionNames: Record<string, string> = {
  worked: 'Student confirmed the fix',
  escalate: 'Sent to TA desk',
  note: 'Attempt recorded',
  check: 'Interpreter check',
}

function ReviewForm({ issue, refresh }: { issue: Issue; refresh: () => void }) {
  const [title, setTitle] = useState(issue.title),
    [solution, setSolution] = useState(''),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('')
  return (
    <form
      className="panel stack reviewform"
      onSubmit={async (e) => {
        e.preventDefault()
        setBusy(true)
        setErr('')
        try {
          await api.approve(issue.issue_id, title.trim(), solution.trim())
          refresh()
        } catch (e) {
          setErr((e as Error).message)
        } finally {
          setBusy(false)
        }
      }}
    >
      <div className="panelhead">
        <ShieldCheck />
        <h2>Publish a lab fix</h2>
      </div>
      <p>
        Only this title, the fix and its environment appear in the library. Remove names and
        personal paths.
      </p>
      <label>
        Public fix title
        <input
          required
          minLength={5}
          maxLength={180}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
      </label>
      <label>
        Reviewed solution
        <textarea
          required
          minLength={10}
          maxLength={6000}
          placeholder="Which exact change worked on the lab machine?"
          value={solution}
          onChange={(e) => setSolution(e.target.value)}
        />
      </label>
      {err && (
        <p className="error" role="alert">
          {err}
        </p>
      )}
      <button className="primary" disabled={busy}>
        Approve for this lab <ArrowRight size={16} />
      </button>
    </form>
  )
}
function Detail({
  issue,
  update,
  refresh,
}: {
  issue: Issue
  update: (i: Issue) => void
  refresh: () => void
}) {
  const [note, setNote] = useState(''),
    [ide, setIde] = useState(issue.followup.ide || ''),
    [terminal, setTerminal] = useState(issue.followup.terminal || '')
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(''),
    [copied, setCopied] = useState('')
  const res = issue.resolution,
    canEdit = issue.editable && issue.status !== 'approved'
  async function change(task: () => Promise<Issue>) {
    setError('')
    setBusy(true)
    try {
      update(await task())
      setNote('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <div className="between">
        <Link className="back" to="/issues">
          <ArrowLeft size={14} /> My issues
        </Link>
        <button
          className="secondary small"
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(window.location.href)
              setCopied('Link copied')
            } catch {
              setCopied('Copy the address from your browser')
            }
          }}
        >
          <Link2 size={14} />
          {copied || 'Copy issue link'}
        </button>
      </div>
      <section className="detailintro">
        <h1>{issue.title}</h1>
        <div className="meta">
          <Status value={issue.status} />
          {[issue.tool, issue.os, issue.version].filter(Boolean).map((s, i) => (
            <span className="tag" key={i}>
              {s}
            </span>
          ))}
        </div>
      </section>
      <div className="issuegrid">
        <div className="stack">
          {issue.solution && (
            <section className="panel approvedpanel">
              <div className="panelhead">
                <ShieldCheck />
                <h2>TA-approved solution</h2>
              </div>
              <p className="prewrap">{issue.solution}</p>
            </section>
          )}
          <section className="panel">
            <div className="panelhead">
              <div className="headicon">
                <ClipboardList size={18} />
              </div>
              <h2>Diagnosis</h2>
            </div>
            <p className="diagnosis">{res.diagnosis}</p>
            {res.warnings?.map((warning, i) => (
              <p key={i} className="notice">
                {warning}
              </p>
            ))}
            {res.steps.map((s, i) => {
              const sources = res.citations.filter((c) => s.evidence_ids?.includes(c.id))
              return (
                <article className="step" key={i}>
                  <span className="stepnum">{String(i + 1).padStart(2, '0')}</span>
                  <div className="stepbody">
                    {sources.some((c) => c.source === 'TA-approved lab fix') && (
                      <div className="approvedlabel">
                        <ShieldCheck size={14} />
                        TA-approved lab fix
                      </div>
                    )}
                    <h3 className="prewrap">{s.instruction}</h3>
                    {s.code && <Code value={s.code} />}
                    {s.expected && (
                      <p className="expect">
                        <b>Look for</b> {s.expected}
                      </p>
                    )}
                    {s.warning && <p className="notice">{s.warning}</p>}
                    {sources.length > 0 ? (
                      <details className="evidence">
                        <summary>
                          <BookOpen size={14} />
                          Why this step?
                          <ChevronDown size={13} />
                        </summary>
                        {sources.map((c) => (
                          <div className="source" key={c.id}>
                            <small>{c.source}</small>
                            <strong>{c.title}</strong>
                            <blockquote>{c.relevant_text}</blockquote>
                            {c.id === 'L1' && <p>{res.retrieval_metadata?.match_reason}</p>}
                            <SourceLink url={c.url} />
                          </div>
                        ))}
                      </details>
                    ) : (
                      <small className="muted">No linked source for this step.</small>
                    )}
                  </div>
                </article>
              )
            })}
          </section>
          {issue.guide === 'interpreter' && (
            <section className="panel stack">
              <h2>Compare interpreter paths</h2>
              <p>Paste the two executable paths printed by the checks above.</p>
              <form
                className="stack"
                onSubmit={(e) => {
                  e.preventDefault()
                  void change(() => api.paths(issue.issue_id, ide, terminal))
                }}
              >
                <div className="fields">
                  <label>
                    IDE output
                    <input
                      value={ide}
                      readOnly={!canEdit}
                      onChange={(e) => setIde(e.target.value)}
                      required
                      placeholder="Path printed in the IDE"
                    />
                  </label>
                  <label>
                    Terminal output
                    <input
                      value={terminal}
                      readOnly={!canEdit}
                      required
                      onChange={(e) => setTerminal(e.target.value)}
                      placeholder="Path printed in the terminal"
                    />
                  </label>
                </div>
                {canEdit && (
                  <button disabled={busy} className="secondary">
                    Compare paths <ArrowRight size={14} />
                  </button>
                )}
              </form>
              {issue.followup.advice && (
                <div className="notice">
                  <strong>{issue.followup.same ? 'Paths match' : 'Different interpreters'}</strong>
                  <p>{issue.followup.advice}</p>
                </div>
              )}
            </section>
          )}
          {taKey() && ['worked', 'needs_ta'].includes(issue.status) && (
            <ReviewForm issue={issue} refresh={refresh} />
          )}
        </div>
        <aside className="stack">
          <section className="panel stack">
            <div className="panelhead">
              <MessageSquare size={18} />
              <h2>Issue progress</h2>
            </div>
            {canEdit ? (
              <>
                <label>
                  Attempt or output
                  <textarea
                    rows={3}
                    placeholder="Record what happened when you tried the check…"
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    maxLength={5000}
                  />
                </label>
                <button
                  className="secondary"
                  disabled={busy || !note.trim()}
                  onClick={() => change(() => api.action(issue.issue_id, 'note', note))}
                >
                  Save attempt
                </button>
                <div className="outcomes">
                  <button
                    className="primary"
                    disabled={busy || issue.status === 'worked'}
                    onClick={() => change(() => api.action(issue.issue_id, 'worked', note))}
                  >
                    <Check size={15} />
                    Worked for me
                  </button>
                  <button
                    className="secondary"
                    disabled={busy || issue.status === 'needs_ta'}
                    onClick={() => change(() => api.action(issue.issue_id, 'escalate', note))}
                  >
                    <ShieldCheck size={15} />
                    Ask a TA
                  </button>
                </div>
              </>
            ) : (
              <p>
                {issue.status === 'approved'
                  ? 'The reviewed fix is available in the lab library.'
                  : 'This is a read-only issue link.'}
              </p>
            )}
            {issue.status === 'needs_ta' && (
              <p className="notice">Your issue and attempts are in the TA review queue.</p>
            )}
            {issue.status === 'worked' && (
              <p className="notice">
                Recorded as working for you. A TA can now review it for the lab.
              </p>
            )}
            {issue.activity.length > 0 && (
              <ul className="timeline">
                {[...issue.activity].reverse().map((a, i) => (
                  <li key={i}>
                    <b>{actionNames[a.action] || a.action}</b>
                    {a.text && <p className="prewrap">{a.text}</p>}
                    <small>{a.at} UTC</small>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <details className="panel original">
            <summary>
              Original error <ChevronDown size={15} />
            </summary>
            <pre>{[issue.problem_text, issue.error_log].filter(Boolean).join('\n')}</pre>
          </details>
          <small className="muted">Diagnosis source · {res.llm_provider_used}</small>
        </aside>
      </div>
      {error && (
        <div role="alert" className="toast error">
          <span>{error}</span>
          <button onClick={() => setError('')}>Dismiss</button>
        </div>
      )}
    </>
  )
}
export function ResolutionPage() {
  const { id = '' } = useParams(),
    state = useData(() => api.issue(id), id)
  if (!state.data) return <State error={state.error} retry={state.retry} />
  return <Detail key={id} issue={state.data} update={state.update} refresh={state.retry} />
}
