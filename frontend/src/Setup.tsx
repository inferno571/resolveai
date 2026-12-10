import {useEffect,useState} from 'react'
import {request} from './api'

interface Check {id:string; title:string; reads:string; source:string}
interface Info {checks:Check[];gemini:boolean;nemotron:boolean}
interface Reading {observation:string;next:string}
async function tone(){
  const ctx=new AudioContext()
  try{
    await ctx.resume()
    const osc=ctx.createOscillator(), gain=ctx.createGain()
    gain.gain.value=0.08;osc.connect(gain).connect(ctx.destination)
    osc.start();osc.stop(ctx.currentTime+0.5)
    await new Promise<void>(resolve=>{osc.onended=()=>resolve()})
  }finally{await ctx.close()}
}
export default function Setup({initial,explain}:{initial?:string;explain:(s:string)=>void}){
  const [info,setInfo]=useState<Info|null>(null),[id,setId]=useState(initial||'audio'),[error,setError]=useState('')
  const [reading,setReading]=useState<Reading|null>(null),[before,setBefore]=useState(''),[busy,setBusy]=useState(false)
  const [interpreter,setInterpreter]=useState(''),[module,setModule]=useState(''),[heard,setHeard]=useState('')
  const [gemini,setGemini]=useState(''),[router,setRouter]=useState(''),[message,setMessage]=useState('')
  const check=info?.checks.find(c=>c.id===id)
  useEffect(()=>{request<Info>('/desktop').then(setInfo).catch(e=>setError(e.message))},[])
  function reset(){setReading(null);setBefore('');setHeard('');setError('')}
  async function run(){
    setBusy(true);setError('')
    try{
      const next=await request<Reading>('/desktop/check',{id,module,interpreter})
      setBefore(reading?.observation || '');setReading(next)
    }catch(e){setError((e as Error).message)}
    finally{setBusy(false)}
  }
  return <><section className="intro"><h1>Check my setup</h1><p>Measure what Windows sees on this PC.</p></section>
    <div className="issuegrid"><section className="panel stack">
    <label>Diagnostic check<select disabled={busy} value={id} onChange={e=>{setId(e.target.value);reset()}}>
    {info?.checks.map(c=><option key={c.id} value={c.id}>{c.title}</option>)}</select></label>
    {check&&<><p>{check.reads}</p>{id==='python'&&<><label>Trusted project interpreter<input disabled={busy} placeholder="C:\project\.venv\Scripts\python.exe" value={interpreter} onChange={e=>{setInterpreter(e.target.value);reset()}}/></label>
    <label>Import name<input disabled={busy} placeholder="numpy" value={module} onChange={e=>{setModule(e.target.value);reset()}}/></label></>}
    <button className="primary" onClick={run} disabled={busy || (id==='python'&&(!module.trim()||!interpreter.trim()))}>{busy?'Checking…':reading?'Check again':'Run check'}</button></>}
    {error&&<p role="alert">{error}</p>}
    {reading&&check&&<><h2>Last observation</h2><pre className="reading">{reading.observation}</pre>
    {before&&(before===reading.observation?<small>Same reading as the previous check.</small>:<details><summary>Previous reading</summary><pre className="reading">{before}</pre></details>)}
    <p>{reading.next}</p><a className="inline" href={check.source} target="_blank" rel="noreferrer">Reference documentation</a>
    <button className="secondary" onClick={()=>explain(check.title+'\nMeasured on my PC:\n'+reading.observation+'\nMy symptom: ')}>Use reading in diagnosis</button></>}
    {id==='audio'&&<><button className="secondary" onClick={async()=>{try{await tone();setHeard('Did you hear the tone through the intended device?')}catch(e){setError((e as Error).message)}}}>Play test tone</button>
    {heard&&<p>{heard}</p>}</>}
    </section><aside className="side"><details className="panel"><summary>Provider keys</summary>
    <form className="stack" onSubmit={async e=>{e.preventDefault();setMessage('')
      try{await request('/desktop/keys',{gemini,nemotron:router});setGemini('');setRouter('');setInfo(await request<Info>('/desktop'));setMessage('Saved for your Windows account.')}
      catch(err){setMessage((err as Error).message)}
    }}><label>Google Gemini {info?.gemini?'· configured':''}<input type="password" autoComplete="off" value={gemini} onChange={e=>setGemini(e.target.value)}/></label>
    <label>OpenRouter {info?.nemotron?'· configured':''}<input type="password" autoComplete="off" value={router} onChange={e=>setRouter(e.target.value)}/></label>
    <button className="secondary" disabled={!gemini&&!router}>Save keys</button>{message&&<p role="status">{message}</p>}</form></details></aside></div></>
}
