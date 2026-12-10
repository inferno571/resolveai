import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowUpRight, BookOpen, Search } from 'lucide-react'
import { request } from './rowcheck'
import type { Answer, Sources } from './rowcheck'

export default function References() {
  const [catalog, setCatalog] = useState<Sources | null>(null)
  const [query, setQuery] = useState('')
  const [model, setModel] = useState(false)
  const [answer, setAnswer] = useState<Answer | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let active = true
    request('/sources').then(r => r.json()).then(data => { if (active) setCatalog(data) })
      .catch(err => { if (active) setError(err.message) })
    return () => { active = false }
  }, [attempt])

  async function search(event: FormEvent) {
    event.preventDefault()
    if (!query.trim() || busy) return
    setBusy(true)
    setError('')
    setAnswer(null)
    try {
      const res = await request('/references', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: query.trim(), use_model: model }) })
      setAnswer(await res.json())
    } catch (err) { setError((err as Error).message) }
    finally { setBusy(false) }
  }
  return <section className="reference-view">
    <h1>Source library<span>.</span></h1>
    <p className="lead">Every check draws on these three published references.</p>
    <form className="search-panel" onSubmit={search}>
      <label htmlFor="question">Look up a CSV question</label>
      <div className="searchline"><Search size={18}/><input id="question" value={query} maxLength={320} disabled={busy}
        placeholder="Why is there a hidden character in my header?" onChange={e => { setQuery(e.target.value); setAnswer(null) }}/>
        <button className="primary" disabled={!query.trim() || busy}>{busy ? 'Searching…' : 'Search'}</button></div>
      {catalog?.model_available && <label className="model"><input type="checkbox" checked={model} onChange={e => setModel(e.target.checked)}/>
        Use OpenRouter to select notes for this question</label>}
    </form>
    {error && <p className="error" role="alert">{error} {!catalog && <button onClick={() => { setError(''); setAttempt(attempt + 1) }}>Retry</button>}</p>}
    {answer && <section className="answers" aria-live="polite"><h2>{answer.citations.length ? answer.mode : 'No matching reference'}</h2>
      {!answer.citations.length && <p>Try a question about headers, row widths, quotes, separators or encoding.</p>}
      {answer.citations.map(c => <article key={c.id}><p>{c.note}</p><a className="inline-link" href={c.url} target="_blank" rel="noreferrer">{c.source} · {c.section} <ArrowUpRight size={14}/></a></article>)}</section>}
    <div className="section-label"><h2>References</h2><span>Curated source notes</span></div>
    {!catalog && !error && <p>Loading references…</p>}
    <div className="source-list">{catalog?.sources.map(s => <a key={s.id} href={s.url} target="_blank" rel="noreferrer">
      <div className="book-icon"><BookOpen size={20}/></div><div><small>{s.publisher}</small><strong>{s.title}</strong><p>{s.subtitle}</p></div><ArrowUpRight size={19}/></a>)}</div>
  </section>
}
