import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, BookOpen, ChevronDown, Search, ShieldCheck } from 'lucide-react'
import { api, useData } from '../api'
import { Code, IssueList, SourceLink, State } from '../ui'

export function HistoryPage() {
  const items = useData(api.mine)
  return (
    <>
      <section className="intro">
        <h1>My issues</h1>
        <p>
          Reopen an issue, record another attempt, or check its review status. This history belongs
          to this browser.
        </p>
      </section>
      {!items.data ? (
        <State error={items.error} retry={items.retry} />
      ) : items.data.length ? (
        <IssueList items={items.data} />
      ) : (
        <div className="empty">
          <BookOpen />
          <h2>No saved issues yet</h2>
          <p>Your first diagnosis will appear here with its steps and evidence.</p>
          <Link className="primary" to="/">
            Diagnose an error <ArrowRight size={15} />
          </Link>
        </div>
      )}
    </>
  )
}
export function CasesPage() {
  const data = useData(async () => {
    const [guides, fixes, references] = await Promise.all([
      api.guides(),
      api.fixes(),
      api.references(),
    ])
    return { guides, fixes, references }
  })
  const [params] = useSearchParams()
  const [tab, setTab] = useState(params.get('status') === 'verified' ? 'TA-approved' : 'All'),
    [search, setSearch] = useState(params.get('q') || '')
  const matches = (...fields: string[]) =>
    fields.join(' ').toLowerCase().includes(search.trim().toLowerCase())
  const fixes =
    data.data?.fixes.filter(
      (f) => (tab === 'All' || tab === 'TA-approved') && matches(f.title, f.solution, f.tool, f.os),
    ) || []
  const guides =
    data.data?.guides.filter(
      (g) =>
        (tab === 'All' || tab === 'Guides') && matches(g.title, g.tool, g.diagnosis, ...g.patterns),
    ) || []
  const references =
    data.data?.references.filter(
      (f) =>
        (tab === 'All' || tab === 'Cases') &&
        matches(f.title, f.error_code, f.solution, f.tool, f.os),
    ) || []
  return (
    <>
      <section className="intro">
        <h1>Lab fixes</h1>
        <p>Find instructions reviewed by your TA and reference guides for common lab errors.</p>
      </section>
      <div className="toolbar">
        <div className="tabs" aria-label="Filter fixes">
          {['All', 'TA-approved', 'Guides', 'Cases'].map((t) => (
            <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>
              {t}
            </button>
          ))}
        </div>
        <label className="search">
          <Search size={16} />
          <input
            type="search"
            aria-label="Search fixes"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search errors or tools"
          />
        </label>
      </div>
      {!data.data ? (
        <State error={data.error} retry={data.retry} />
      ) : (
        <div className="fixlist">
          {fixes.map((f) => (
            <details className="fix" key={f.id}>
              <summary>
                <span className="listicon approvedicon">
                  <ShieldCheck size={20} />
                </span>
                <div className="grow">
                  <small>TA-approved lab fix</small>
                  <strong>{f.title}</strong>
                </div>
                <span className="tag">{f.tool || 'Lab'}</span>
                <ChevronDown size={16} />
              </summary>
              <div className="fixcontent">
                <p className="prewrap">{f.solution}</p>
                {(f.os || f.version) && (
                  <small>{[f.os, f.version].filter(Boolean).join(' · ')}</small>
                )}
              </div>
            </details>
          ))}
          {guides.map((g) => (
            <details className="fix" key={g.id}>
              <summary>
                <span className="listicon">
                  <BookOpen size={18} />
                </span>
                <div className="grow">
                  <small>Reference guide</small>
                  <strong>{g.title}</strong>
                </div>
                <span className="tag">{g.tool}</span>
                <ChevronDown size={16} />
              </summary>
              <div className="fixcontent">
                <p>{g.diagnosis}</p>
                {g.steps.map((s, i) => (
                  <div className="guidestep" key={i}>
                    <strong>
                      {i + 1}. {s.instruction}
                    </strong>
                    {s.code && <Code value={s.code} />}
                    <p>{s.expected}</p>
                  </div>
                ))}
                <SourceLink url={g.url} />
              </div>
            </details>
          ))}
          {references.map((f) => (
            <details className="fix" key={f.id}>
              <summary>
                <span className="listicon">
                  <BookOpen size={18} />
                </span>
                <div className="grow">
                  <small>Case reference</small>
                  <strong>{f.title}</strong>
                </div>
                <span className="tag">{f.tool || 'Lab'}</span>
                <ChevronDown size={16} />
              </summary>
              <div className="fixcontent">
                <p>{[f.tool, f.os, f.version].filter(Boolean).join(' · ')}</p>
                {f.error_code && <Code value={f.error_code} />}
                <p className="prewrap">{f.solution}</p>
                <SourceLink url={f.source_url} />
              </div>
            </details>
          ))}
          {!fixes.length && !guides.length && !references.length && (
            <div className="empty">
              <Search />
              <h2>{search ? 'No matching fixes' : 'No approved lab fixes yet'}</h2>
              <p>
                {search
                  ? 'Try another error message or tool name.'
                  : 'Fixes appear here after a TA reviews a student issue.'}
              </p>
            </div>
          )}
        </div>
      )}
    </>
  )
}
