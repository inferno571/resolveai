import { useEffect, useRef, useState } from 'react'
import { ArrowRight, BookOpen, Braces, FileCode2, GitBranch, ScanLine, Volume2 } from 'lucide-react'
import Setup from './Setup'
import Live from './Live'
import {suggestedCheck} from './checkSuggestions'
import { desktop, request } from './api'
import type { Catalog, Diagnosis } from './api'
import Resolution from './Resolution'
import ManualSources from './ManualSources'
import LabEvidence from './LabEvidence'
import CheckPermission from './CheckPermission'
import type {AgentCheck, CheckResult} from './CheckPermission'

type Plan = {check: AgentCheck | null; model_used?: string; model_error?: string}
const modelNames: Record<string, string> = {
  'gemini-4-hydrogen': 'Gemini 4 Hydrogen',
  'gemini-3.8-flash': 'Gemini 3.8 Flash',
  'gemini-3.5-flash-lite': 'Gemini 3.5 Flash-Lite',
  openrouter: 'NVIDIA via OpenRouter',
}

const labSamples: Record<string,{name:string; signature:string; text:string; icon:typeof Braces}> = {
  'Programming lab': {name:'C++ link error', signature:'undefined reference', text:'G++ produces an object file with -c, but linking my C++ project reports an undefined reference.', icon:Braces},
  'Database lab': {name:'SQLite constraint failure', signature:'FOREIGN KEY constraint failed', text:'SQLite rejects my INSERT with FOREIGN KEY constraint failed. How can I check the child and parent rows?', icon:FileCode2},
  'Networks lab': {name:'Lab hostname fails', signature:'DNS lookup failed', text:'My Windows PC can reach the lab server by IP address, but its hostname fails to resolve in DNS.', icon:ScanLine},
  'Digital electronics lab': {name:'NAND output mismatch', signature:'SN74HC00 truth table', text:'In my SN74HC00 simulation the NAND output stays high when both inputs are high. What does the truth table predict?', icon:GitBranch},
}
const samples = [
  ...(desktop ? [{name:'Silent headphones', icon:Volume2, signature:'Check the default audio output', text:'My headphones are plugged in, but sound comes from my monitor.'}] : []),
  {name:'Python import error', icon:Braces, signature:"No module named 'numpy'", text:"ModuleNotFoundError: No module named 'numpy'\npip says numpy is already installed, but the import fails in my IDE."},
  {name:'Missing Git repository', icon:GitBranch, signature:'fatal: not a git repository', text:'fatal: not a git repository (or any of the parent directories): .git'},
  {name:'Missing requirements file', icon:FileCode2, signature:'Could not open requirements file', text:"ERROR: Could not open requirements file: [Errno 2] No such file or directory: 'requirements.txt'"},
]
export default function App() {
  const [page,setPage] = useState(window.location.hash)
  const sources = page === '#sources'
  const checks = desktop && page === '#checks'
  const [catalog,setCatalog] = useState<Catalog | null>(null), [loadError,setLoadError] = useState(''), [tries,setTries] = useState(0)
  const [problem,setProblem] = useState(''), [ai,setAI] = useState(true), [busy,setBusy] = useState(false)
  const [lab,setLab] = useState('')
  const [model,setModel] = useState(() => {
    const saved = localStorage.getItem('resolveai.text-model')
    return saved && Object.prototype.hasOwnProperty.call(modelNames,saved) ? saved : ''
  })
  const [plan,setPlan] = useState<Plan | null>(null), [reading,setReading] = useState<CheckResult | null>(null)
  const [share,setShare] = useState(false)
  const running = useRef(false)
  const online = Boolean(ai && catalog?.model_available)
  const [result,setResult] = useState<Diagnosis | null>(null), [error,setError] = useState('')
  const input = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    const change = () => setPage(window.location.hash)
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [])
  useEffect(() => {
    let current = true
    request<Catalog>('/sources').then(c => {if(current){setCatalog(c);setLoadError('')}})
      .catch(err => {if(current)setLoadError(err.message)})
    return () => {current = false}
  }, [tries,page])
  function home() {setResult(null);setPlan(null);setReading(null);setError('')}
  async function submit(withCheck: boolean) {
    if (!problem.trim() || running.current || (online && !model)) return
    running.current=true;setBusy(true);setError('')
    try {
      if (desktop && withCheck) {
        const proposal = await request<Plan>('/desktop/plan', {
          problem:problem.trim(), model:model || undefined, use_model:online, fallback:suggestedCheck(problem),
        })
        if (proposal.check) {setPlan(proposal);setShare(online);return}
      }
      const diagnosis = await request<Diagnosis>('/diagnose',{error:problem.trim(),use_model:online,lab,model:model || undefined})
      setPlan(null);setResult(diagnosis)
    } catch (err) {setError((err as Error).message)}
    finally {running.current=false;setBusy(false)}
  }
  async function allow() {
    if (!plan?.check || running.current) return
    running.current=true;setBusy(true);setError('')
    try {
      setReading(await request<CheckResult>('/desktop/check',{id:plan.check.id,problem,lab,model:model || undefined,explain:online && share}))
    } catch (err) {setError((err as Error).message)}
    finally {running.current=false;setBusy(false)}
  }
  return <><a className="skip" href="#content">Skip to content</a>
    <header className="top"><div className="shell topinner">
      <a className="brand" href="#diagnose" onClick={home}><img className="mark" src="/favicon.svg" alt=""/>Resolve<b>AI</b></a>
      <div className="navsplit"/><span className="workspace">{desktop?'Desktop':'Lab workspace'}</span>
      <nav aria-label="Lab navigation"><a className={sources || checks ? '' : 'active'} aria-current={sources || checks ? undefined : 'page'} href="#diagnose"><ScanLine/>Diagnose</a>
      {desktop && <a className={checks?'active':''} href="#checks">Check my setup</a>}
      <a className={sources ? 'active' : ''} aria-current={sources ? 'page' : undefined} href="#sources"><BookOpen/>Sources</a></nav></div></header>
    <main id="content" className="shell main">{checks ? <Setup initial={suggestedCheck(problem)} explain={s=>{setProblem(s);home();window.location.hash="diagnose"}}/> : sources ? <>
      <section className="intro"><h1>Reference sources</h1><p>ResolveAI searches saved manual excerpts and short notes based on the linked references. For a lab report, it ranks passages from that workspace by matching terms. With AI enabled, the selected model receives up to four matches alongside the report. This is retrieval-augmented generation (RAG).</p></section>
      {loadError && <p role="alert">{loadError} <button className="secondary" onClick={() => setTries(tries+1)}>Retry</button></p>}
      {!catalog && !loadError && <p>Loading sources…</p>}
      {catalog && <ManualSources catalog={catalog} initialLab={lab}/>}
    </> : result ? <Resolution result={result} back={home}/> : plan?.check ? <div className="stack">
      <section className="intro"><h1>{reading ? 'What your PC reported' : 'Suggested PC check'}</h1><p className="prewrap">{problem}</p></section>
      {reading ? <section className="panel stack"><h2>{plan.check.title}</h2><pre className="reading">{reading.observation}</pre>
        {reading.interpretation && <p>{reading.interpretation}</p>}{reading.model_used && <small>Reviewed by {reading.model_used}</small>}
        {reading.review_error && <p role="status">{reading.review_error} Your reading is available above.</p>}
        <h3>Next step</h3><p>{reading.next}</p></section>
        : <CheckPermission check={plan.check} busy={busy} onAllow={allow} onDecline={()=>{setPlan(null);void submit(false)}}>
          <small>{plan.model_used ? 'Suggested by '+plan.model_used : 'Suggested locally'}{plan.model_error ? ' · '+plan.model_error : ''}</small>
          {online && <label className="model-option"><input type="checkbox" checked={share} disabled={busy} onChange={e=>setShare(e.target.checked)}/>
            Send the reading for interpretation using {modelNames[model]}.</label>}
        </CheckPermission>}
      <LabEvidence passages={reading?.lab_passages}/>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="secondary" disabled={busy} onClick={home}>Back to problem</button>
    </div> : <>
      <section className="intro"><h1>Diagnose an error</h1><p>Describe what went wrong on your PC or paste an error from your lab exercise.</p></section>
      <div className="diagnosegrid"><section className="panel composer"><form onSubmit={async e => {
        e.preventDefault();await submit(true)
      }}><div className="labfields"><label>Workspace<select disabled={busy} value={lab} onChange={e => setLab(e.target.value)}>
        <option value="">General troubleshooting</option>
        {Object.keys(labSamples).map(name => <option key={name}>{name}</option>)}
      </select></label></div><label className="fieldtitle" htmlFor="problem">Error or lab problem</label>
        <textarea className="errorinput" id="problem" ref={input} required maxLength={12000} disabled={busy} value={problem} onChange={e => setProblem(e.target.value)} placeholder="What were you trying to do, and what happened?"/>
        <label className="text-model-field">Text model<select required={online} value={model} disabled={busy} onChange={e=>{setModel(e.target.value);localStorage.setItem('resolveai.text-model',e.target.value)}}>
          <option value="" disabled>Select a model</option>
          {Object.entries(modelNames).map(([id,name])=><option key={id} value={id}>{name}{id==='openrouter' && catalog ? ' · '+catalog.openrouter_model : ''}</option>)}
        </select></label>
        {catalog?.model_available ? <label className="model-option"><input type="checkbox" checked={ai} disabled={busy} onChange={e=>setAI(e.target.checked)}/>Send the report to the selected text model</label>
          : <small>{!catalog ? 'Loading model settings…' : desktop ? 'Local checks are available. Add a key under Check my setup → Provider keys for AI diagnosis.' : 'Offline mode. Configure a Gemini or OpenRouter key to enable AI diagnosis.'}</small>}
        {error && <p role="alert" className="error">{error}</p>}
        <div className="submitrow"><button className="primary" disabled={busy || !problem.trim() || (online && !model)}>{busy ? 'Finding a diagnostic step…' : desktop ? 'Troubleshoot' : 'Diagnose error'}<ArrowRight size={15}/></button></div>
      </form></section><aside className="side">{desktop && <Live useNvidia={()=>{
        setModel('openrouter');localStorage.setItem('resolveai.text-model','openrouter');setAI(true);input.current?.focus()
      }}/>}<section className="examples"><h2>Try a sample error</h2><div className="samplelist">
        {(labSamples[lab] ? [labSamples[lab]] : samples).map(s => <button key={s.name} disabled={busy} onClick={() => {setProblem(s.text);setError('');input.current?.focus()}}>
          <span className="sampleicon"><s.icon size={18}/></span><span className="sampletext">{s.name}<code>{s.signature}</code></span></button>)}
      </div></section><a className="librarycard" href="#sources"><BookOpen size={20}/><div><strong>Reference sources</strong><small>{lab && catalog ? [...new Set(catalog.documents.filter(d=>d.workspace===lab).map(d=>d.publisher))].join(' · ') : 'Browse the documents used in lab diagnoses'}</small></div><ArrowRight size={16}/></a></aside></div>
    </>}</main></>
}
