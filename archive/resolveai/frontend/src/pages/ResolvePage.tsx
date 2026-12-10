import { useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  Braces,
  ChevronDown,
  CircleHelp,
  FileCode2,
  GitBranch,
} from 'lucide-react'
import { api, useData } from '../api'

const examples = [
  {
    name: 'Python import error',
    signature: "No module named 'numpy'",
    tool: 'Python',
    icon: Braces,
    error:
      "ModuleNotFoundError: No module named 'numpy'\npip says numpy is already installed, but the import fails in my IDE.",
  },
  {
    name: 'Missing Git repository',
    signature: 'fatal: not a git repository',
    tool: 'Git',
    icon: GitBranch,
    error: 'fatal: not a git repository (or any of the parent directories): .git',
  },
  {
    name: 'Missing requirements file',
    signature: 'Could not open requirements file',
    tool: 'pip',
    icon: FileCode2,
    error:
      "ERROR: Could not open requirements file: [Errno 2] No such file or directory: 'requirements.txt'",
  },
]
export function ResolvePage() {
  const navigate = useNavigate(),
    box = useRef<HTMLTextAreaElement>(null)
  const [problem, setProblem] = useState(''),
    [os, setOS] = useState(''),
    [version, setVersion] = useState(''),
    [busy, setBusy] = useState(false),
    [error, setError] = useState('')
  const overview = useData(api.overview)
  async function submit(e: React.FormEvent) {
    e.preventDefault()
    if (busy) return
    if (problem.trim().length < 10) {
      setError('Paste an error or describe the problem in at least 10 characters.')
      box.current?.focus()
      return
    }
    setBusy(true)
    setError('')
    try {
      const issue = await api.create(problem.trim(), os, version)
      navigate('/resolve/' + issue.issue_id)
    } catch (e) {
      setError((e as Error).message)
      setBusy(false)
    }
  }
  return (
    <>
      <section className="intro">
        <h1>Diagnose an error</h1>
        <p>Paste your error to find a diagnostic check or a fix someone in your lab has used.</p>
      </section>
      <div className="diagnosegrid">
        <section className="panel composer">
          <form onSubmit={submit}>
            <label className="fieldtitle" htmlFor="problem">
              Error message or traceback
            </label>
            <p className="fieldhint" id="error-hint">
              Include the command you ran and the output it gave you.
            </p>
            <textarea
              className="errorinput"
              ref={box}
              id="problem"
              aria-describedby="error-hint"
              value={problem}
              maxLength={12000}
              onChange={(e) => setProblem(e.target.value)}
              placeholder="Paste terminal output here…"
            />
            <details className="env">
              <summary>
                Environment details <span>Optional</span>
                <ChevronDown size={15} />
              </summary>
              <div className="fields">
                <label>
                  Operating system
                  <select value={os} onChange={(e) => setOS(e.target.value)}>
                    <option value="">Detect from error</option>
                    {['Windows', 'Linux', 'macOS'].map((x) => (
                      <option value={x.toLowerCase()} key={x}>
                        {x}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Tool version
                  <input
                    value={version}
                    onChange={(e) => setVersion(e.target.value)}
                    placeholder="e.g. Python 3.12"
                    maxLength={80}
                  />
                </label>
              </div>
            </details>
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
            <div className="submitrow">
              <small>Anyone with the issue link can view its log.</small>
              <button className="primary" disabled={busy}>
                {busy ? 'Diagnosing…' : 'Diagnose error'}
                <ArrowRight size={15} />
              </button>
            </div>
          </form>
        </section>
        <aside className="side">
          <section className="examples">
            <h2>Try a sample error</h2>
            <div className="samplelist">
              {examples.map((s) => (
                <button
                  key={s.tool}
                  disabled={busy}
                  onClick={() => {
                    setProblem(s.error)
                    setError('')
                    box.current?.focus()
                  }}
                >
                  <span className="sampleicon">
                    <s.icon size={18} />
                  </span>
                  <span className="sampletext">
                    {s.name}
                    <code>{s.signature}</code>
                  </span>
                </button>
              ))}
            </div>
          </section>
          <Link className="librarycard" to="/cases">
            <BookOpen size={21} />
            <div>
              <strong>Lab fix library</strong>
              <small>
                {overview.data
                  ? overview.data.guides +
                    ' guides · ' +
                    overview.data.approved +
                    ' TA-approved ' +
                    (overview.data.approved === 1 ? 'fix' : 'fixes')
                  : 'Browse guides and reviewed fixes'}
              </small>
            </div>
            <ArrowRight size={16} />
          </Link>
        </aside>
      </div>
      <div className="footnote">
        <CircleHelp size={15} />
        <span>
          Still stuck after a check? Send your saved issue and attempted steps to the TA desk.
        </span>
      </div>
    </>
  )
}
