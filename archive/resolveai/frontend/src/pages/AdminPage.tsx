import { useState } from 'react'
import { ArrowRight, FlaskConical, Inbox, KeyRound, LogOut, ShieldCheck } from 'lucide-react'
import { api, saveTA, taKey, useData, type Run } from '../api'
import { IssueList, State } from '../ui'

const modes = [
  ['full', 'Manuals + cases'],
  ['rag_only', 'Manuals only'],
  ['cbr_only', 'Cases only'],
  ['llm_only', 'Model only'],
]
const samples = [
  'In the lab notebook the numpy import fails, although installing it in my terminal says the requirement is satisfied.',
  'I opened a terminal one directory above my clone. Running git status there says it cannot find a repository.',
  'After opening my IDE from a different folder, installing dependencies with the relative requirements file path fails.',
]
type Grade = '' | 'pass' | 'fail'
type Row = { mode: string; name: string; run?: Run; error?: string }
type Mark = {
  mode: string
  provider: string
  prompt: string
  elapsed: number
  fix: Grade
  evidence: Grade
}
const gradeKey = 'resolveai.evaluations.v1'
function savedMarks(): Mark[] {
  try {
    return JSON.parse(localStorage.getItem(gradeKey) || '[]') as Mark[]
  } catch {
    return []
  }
}
function Evaluation() {
  const [prompt, setPrompt] = useState(samples[0]),
    [provider, setProvider] = useState('openrouter'),
    [index, setIndex] = useState(0),
    [rows, setRows] = useState<Row[]>([]),
    [busy, setBusy] = useState(false)
  const [marks, setMarks] = useState(savedMarks)
  function grade(row: Row, field: 'fix' | 'evidence', value: Grade) {
    if (!row.run) return
    const other = marks.filter(
      (m) => !(m.mode === row.mode && m.provider === provider && m.prompt === prompt),
    )
    const existing = marks.find(
      (m) => m.mode === row.mode && m.provider === provider && m.prompt === prompt,
    )
    const next = [
      ...other,
      {
        mode: row.mode,
        provider,
        prompt,
        elapsed: row.run.elapsed_ms,
        fix: '' as Grade,
        evidence: '' as Grade,
        ...existing,
        [field]: value,
      },
    ]
    localStorage.setItem(gradeKey, JSON.stringify(next))
    setMarks(next)
  }
  async function compare(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setRows([])
    try {
      for (const [mode, name] of modes) {
        const row: Row = { mode, name }
        try {
          row.run = await api.evaluate(prompt, mode, provider)
          setMarks((old) => {
            const kept = old.filter(
              (g) => !(g.mode === mode && g.provider === provider && g.prompt === prompt),
            )
            localStorage.setItem(gradeKey, JSON.stringify(kept))
            return kept
          })
        } catch (e) {
          row.error = (e as Error).message
        }
        setRows((list) => [...list, row])
      }
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="panel stack">
      <div className="panelhead">
        <FlaskConical />
        <h2>Compare retrieval modes</h2>
      </div>
      <p>
        Run the same problem through all four pipelines with one model. Expand each result to
        inspect its steps and linked evidence.
      </p>
      <form className="stack" onSubmit={compare}>
        <div className="fields">
          <label>
            Evaluation example
            <select
              disabled={busy}
              aria-label="Evaluation example"
              value={index}
              onChange={(e) => {
                const n = Number(e.target.value)
                setIndex(n)
                setPrompt(samples[n])
                setRows([])
              }}
            >
              {['Python environment', 'Git working directory', 'Dependency file path'].map(
                (s, i) => (
                  <option key={s} value={i}>
                    {s}
                  </option>
                ),
              )}
            </select>
          </label>
          <label>
            Provider
            <select
              disabled={busy}
              aria-label="Provider"
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value)
                setRows([])
              }}
            >
              <option value="openrouter">OpenRouter · Nemotron 3 Ultra (free)</option>
              <option value="ollama">Ollama</option>
            </select>
          </label>
        </div>
        <label>
          Test problem
          <textarea
            required
            minLength={10}
            disabled={busy}
            value={prompt}
            onChange={(e) => {
              setPrompt(e.target.value)
              setRows([])
            }}
          />
        </label>
        <button className="primary" disabled={busy}>
          {busy ? 'Running comparisons…' : 'Run comparison'}
          <ArrowRight size={15} />
        </button>
      </form>
      <div aria-live="polite" className="stack">
        {rows.map((r) => (
          <details className="evalrow" key={r.mode}>
            <summary>
              <strong>{r.name}</strong>
              <span>
                {r.run
                  ? (r.run.elapsed_ms / 1000).toFixed(1) +
                    's · ' +
                    r.run.response.citations.length +
                    ' linked sources'
                  : 'Unavailable'}
              </span>
            </summary>
            {r.error ? (
              <p>{r.error}</p>
            ) : (
              r.run && (
                <>
                  <p>{r.run.response.diagnosis}</p>
                  {r.run.response.steps.map((s, i) => (
                    <p key={i}>
                      <b>{i + 1}.</b> {s.instruction} {s.code && <code>{s.code}</code>}{' '}
                      {s.evidence_ids?.join(', ')}
                    </p>
                  ))}
                  {r.run.response.citations.map((c) => (
                    <blockquote key={c.id}>
                      <b>
                        {c.id} · {c.title}
                      </b>
                      <br />
                      {c.relevant_text}
                    </blockquote>
                  ))}
                  <div className="fields">
                    {(['fix', 'evidence'] as const).map((field) => (
                      <label key={field}>
                        {field === 'fix'
                          ? 'Did the fix work?'
                          : 'Do the sources support the steps?'}
                        <select
                          value={
                            marks.find(
                              (m) =>
                                m.mode === r.mode && m.provider === provider && m.prompt === prompt,
                            )?.[field] || ''
                          }
                          onChange={(e) => grade(r, field, e.target.value as Grade)}
                        >
                          <option value="">Ungraded</option>
                          <option value="pass">Yes</option>
                          <option value="fail">No</option>
                        </select>
                      </label>
                    ))}
                  </div>
                </>
              )
            )}
          </details>
        ))}
      </div>
      {marks.some((m) => m.provider === provider) && (
        <section className="stack">
          <h2>Reviewed results</h2>
          <p>Passing checks out of graded prompts for {provider}, saved in this browser.</p>
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Mode</th>
                  <th>Working fixes</th>
                  <th>Supported steps</th>
                  <th>Mean run time</th>
                </tr>
              </thead>
              <tbody>
                {modes.map(([key, name]) => {
                  const subset = marks.filter(
                    (m) => m.mode === key && m.provider === provider && (m.fix || m.evidence),
                  )
                  const rate = (field: 'fix' | 'evidence') =>
                    subset.filter((m) => m[field] === 'pass').length +
                    ' / ' +
                    subset.filter((m) => m[field]).length
                  return (
                    <tr key={key}>
                      <td>{name}</td>
                      <td>{rate('fix')}</td>
                      <td>{rate('evidence')}</td>
                      <td>
                        {subset.length
                          ? (
                              subset.reduce((sum, m) => sum + m.elapsed, 0) /
                              subset.length /
                              1000
                            ).toFixed(1) + 's'
                          : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </section>
  )
}
export function AdminPage() {
  const [key, setKey] = useState(taKey()),
    [entry, setEntry] = useState(''),
    [error, setError] = useState(''),
    [busy, setBusy] = useState(false),
    [tab, setTab] = useState('Review queue')
  const queue = useData(() => (key ? api.queue(key) : Promise.resolve([])), key)
  async function unlock(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api.queue(entry.trim())
      saveTA(entry.trim())
      setKey(entry.trim())
      setEntry('')
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <section className="intro">
        <h1>TA desk</h1>
        <p>
          Review student attempts, publish a fix for the lab, or compare the troubleshooting
          pipelines.
        </p>
      </section>
      {!key ? (
        <form onSubmit={unlock} className="panel stack unlock">
          <div className="panelhead">
            <KeyRound />
            <h2>TA access</h2>
          </div>
          <p>Use the workspace key supplied by the person running this lab.</p>
          <label>
            TA key
            <input
              autoComplete="off"
              type="password"
              required
              value={entry}
              onChange={(e) => setEntry(e.target.value)}
            />
          </label>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button disabled={busy} className="primary">
            <ShieldCheck size={16} />
            Open TA desk
          </button>
        </form>
      ) : (
        <>
          <div className="toolbar">
            <div className="tabs">
              {['Review queue', 'Evaluation'].map((t) => (
                <button
                  aria-pressed={tab === t}
                  key={t}
                  onClick={() => {
                    setTab(t)
                    if (t === 'Review queue') queue.retry()
                  }}
                >
                  {t}
                </button>
              ))}
            </div>
            <button
              className="secondary small"
              onClick={() => {
                saveTA('')
                setKey('')
              }}
            >
              <LogOut size={14} />
              Lock desk
            </button>
          </div>
          {tab === 'Evaluation' ? (
            <Evaluation />
          ) : !queue.data ? (
            <State error={queue.error} retry={queue.retry} />
          ) : queue.data.length ? (
            <IssueList items={queue.data} />
          ) : (
            <div className="empty">
              <Inbox />
              <h2>The review queue is clear</h2>
              <p>Student requests and confirmed fixes will appear here for review.</p>
              <button className="secondary" onClick={queue.retry}>
                Refresh queue
              </button>
            </div>
          )}
        </>
      )}
    </>
  )
}
