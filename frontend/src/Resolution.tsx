import { useState } from 'react'
import { ArrowLeft, BookOpen, Check, ChevronDown, Clipboard, ExternalLink } from 'lucide-react'
import type { Diagnosis, Step } from './api'
import { request } from './api'
import LabEvidence from './LabEvidence'

function CheckStep({step, number}: {step: Step; number: number}) {
  const [copied, setCopied] = useState('')
  async function copy() {
    try { await navigator.clipboard.writeText(step.code); setCopied('Copied') }
    catch { setCopied('Select the command to copy it.') }
  }
  return <div className="step"><span className="stepnum">{number}</span><div className="stepbody">
    <h3>{step.instruction}</h3>
    {step.code && <div className="code"><pre>{step.code}</pre><button onClick={copy} aria-label="Copy command"><Clipboard size={14}/>{copied || 'Copy'}</button></div>}
    <p className="expect"><b>Expected</b> {step.expected}</p>
    <details className="evidence"><summary><BookOpen size={14}/>Why this step?<ChevronDown size={13}/></summary>
      <p>{step.evidence}</p>
      {step.passages.map(p => <div className="source" key={p.id}><blockquote>{p.text}</blockquote>
        <a className="inline" href={p.url} target="_blank" rel="noreferrer">{p.publisher} {p.version} · {p.section}<ExternalLink size={12}/></a></div>)}
      {!step.passages.length && step.url && <a className="inline" href={step.url} target="_blank" rel="noreferrer">{step.reference}<ExternalLink size={12}/></a>}
    </details></div></div>
}

function Interpreters() {
  const [ide,setIde] = useState(''), [terminal,setTerminal] = useState('')
  const [message,setMessage] = useState(''), [busy,setBusy] = useState(false)
  return <form className="panel stack" onSubmit={async e => {
    e.preventDefault(); setBusy(true)
    try { const r = await request<{message:string}>('/interpreters', {'IDE path':ide,'terminal path':terminal}); setMessage(r.message) }
    catch(err) { setMessage((err as Error).message) } finally { setBusy(false) }
  }}><h2>Compare your results</h2>
    <label>IDE interpreter<input required disabled={busy} maxLength={2048} value={ide} onChange={e => {setIde(e.target.value);setMessage('')}} placeholder="Path printed in the IDE"/></label>
    <label>Terminal interpreter<input required disabled={busy} maxLength={2048} value={terminal} onChange={e => {setTerminal(e.target.value);setMessage('')}} placeholder="Path printed in the terminal"/></label>
    <button className="secondary" disabled={busy}>Compare paths</button>{message && <p role="status">{message}</p>}
  </form>
}

function CaseNote({id}: {id: string}) {
  const key = 'resolveai.fix.' + id
  const [saved,setSaved] = useState(() => {try {return localStorage.getItem(key) || ''} catch {return ''}})
  const [editing,setEditing] = useState(false), [draft,setDraft] = useState(saved), [error,setError] = useState('')
  return <section className="panel stack"><h2>{saved ? 'Your previous fix' : 'Did it work?'}</h2>
    {saved && !editing && <p className="case-note">{saved}</p>}
    <small>{saved ? 'Saved in this browser for the same error text.' : 'Keep the fix that worked for this error on this device.'}</small>
    {editing ? <form className="stack" onSubmit={e => {e.preventDefault(); if (!draft.trim()) return
      try {localStorage.setItem(key,draft.trim());setSaved(draft.trim());setEditing(false);setError('')}
      catch {setError('Browser storage is unavailable. Copy your note to keep it.')}
    }}><label>What fixed it?<textarea required maxLength={1200} value={draft} onChange={e => setDraft(e.target.value)}/></label>
      <div className="meta"><button className="primary" disabled={!draft.trim()}><Check size={14}/>Save fix</button>
      <button type="button" className="secondary" onClick={() => setEditing(false)}>Cancel</button></div>
      {error && <p role="alert">{error}</p>}</form>
      : <button className="secondary" onClick={() => {setDraft(saved);setEditing(true)}}>{saved ? 'Edit fix' : 'Record my fix'}</button>}
  </section>
}

export default function Resolution({result, back}: {result: Diagnosis; back: () => void}) {
  return <><button className="secondary small" onClick={back}><ArrowLeft size={14}/> Back to error</button>
    {result.model_used && <p><small>Text model · {result.model_used}</small></p>}
    {result.guide && result.model_error && <p className="notice">{result.model_error} Showing local guidance.</p>}
    {result.guide === null ? <section className="detailintro"><h1>{result.title || 'More detail needed'}</h1><p>{result.message}</p></section> :
    <><section className="detailintro"><div className="meta"><span className="tag">{result.guide.tool}</span><small>{result.mode}</small></div>
      <h1>{result.guide.title}</h1><p>{result.guide.diagnosis}</p></section>
      <div className="issuegrid"><section className="panel"><h2>Diagnostic checks</h2>
        {result.matched_line && <div className="matched"><small>Matched error</small><pre>{result.matched_line}</pre></div>}
        {result.guide.steps.map((s,i) => <CheckStep key={s.instruction} step={s} number={i+1}/>)}</section>
        <aside className="side"><LabEvidence passages={result.lab_passages}/>{result.guide.id === 'interpreter' && <Interpreters/>}
          {result.related_case && <details className="panel lab-case"><summary><BookOpen size={15}/>Similar lab case<ChevronDown size={14}/></summary>
            <small>Reproduced example</small><p>{result.related_case.observed}</p><p>{result.related_case.outcome}</p></details>}
          <CaseNote key={result.case_key} id={result.case_key}/></aside></div></>}
  </>
}
