import {useState} from 'react'
import {ExternalLink} from 'lucide-react'
import {request} from './api'
import type {Catalog, Passage} from './api'

const descriptions: Record<string,string> = {
  Python:'Interpreter paths, imports, virtual environments and exceptions.',
  pip:'Package installation, requirements files and environment inspection.',
  Git:'Repository roots, working trees and remote configuration.',
}

export default function ManualSources({catalog,initialLab}: {catalog: Catalog; initialLab:string}) {
  const [lab,setLab] = useState(initialLab)
  const documents = catalog.documents.filter(d => !lab || d.workspace === lab)
  const count = documents.reduce((sum,d) => sum+d.passages,0)
  const workspaces = [...new Set(catalog.documents.map(d=>d.workspace))]
  const publishers = [...new Set(documents.map(d=>d.publisher))]
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState<Passage[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  return <div className="stack"><form className="panel" onSubmit={async event => {
    event.preventDefault()
    if (!query.trim() || busy) return
    setError(''); setBusy(true); setHits(null)
    try {setHits((await request<{passages: Passage[]}>('/sources/search', {query,lab})).passages)}
    catch (err) {setError((err as Error).message)} finally {setBusy(false)}
  }}><label>Workspace<select value={lab} disabled={busy} onChange={e=>{setLab(e.target.value);setHits(null);setError('')}}>
      <option value="">All workspaces</option>{workspaces.map(w=><option key={w}>{w}</option>)}</select></label>
    <label>Search {count} passages<input maxLength={320} value={query} disabled={busy}
    placeholder="e.g. sys.executable or git remote get-url" onChange={e => {setQuery(e.target.value);setHits(null)}}/></label>
    <div className="submitrow"><button className="primary" disabled={!query.trim() || busy}>{busy ? 'Searching…' : 'Search sources'}</button></div>
    {error && <p role="alert">{error}</p>}
    {hits && <div aria-live="polite">{hits.length === 0 && <p>No matching passage. Try a command, option or error name.</p>}
      {hits.map(p => <article className="source" key={p.id}><a className="inline" href={p.url} target="_blank" rel="noreferrer">{p.publisher} {p.version} · {p.section}<ExternalLink size={12}/></a><p>{p.text}</p></article>)}</div>}
    </form><div className="source-columns">{publishers.map(tool => {
      const docs = documents.filter(d => d.publisher === tool)
      return <section key={tool} className="panel stack"><h2>{tool}</h2><p>{descriptions[tool] || docs.map(d=>d.summary).join(' · ')}</p><details><summary>Browse {docs.length} {docs.length===1 ? 'document' : 'documents'}</summary>
        <div className="stack">{docs.map(d => <a className="inline source-link" key={d.url} href={d.url} target="_blank" rel="noreferrer">{d.title}<ExternalLink size={12}/></a>)}</div></details></section>
    })}</div></div>
}
