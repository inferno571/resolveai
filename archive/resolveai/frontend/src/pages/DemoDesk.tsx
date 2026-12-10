import { useState } from 'react'
import { mentorApi, useData, downloadJSON } from '../api'
import { State } from '../ui'
export function DemoDesk() {
  const state=useData(mentorApi.readiness)
  const [result,setResult]=useState(''),[busy,setBusy]=useState(false)
  async function test(){setBusy(true);setResult('');try{const r=await mentorApi.testModel();setResult(r.status==='success'?`${r.model}: ${r.response} (${r.latency_ms} ms)`:r.error||'Generation failed.');state.retry()}catch(e){setResult((e as Error).message)}finally{setBusy(false)}}
  async function exportRuns(){try{downloadJSON('resolveai-evaluation-runs.json',await mentorApi.evaluations())}catch(e){setResult((e as Error).message)}}
  if(!state.data)return <State error={state.error} retry={state.retry}/>
  const d=state.data
  return <section className="panel stack"><h2>Demo readiness</h2><p>Reference guidance is available with local material. Live generation is a separate check.</p>
    <div className="replaystats"><div><strong>{d.assignments}</strong><span>Sample assignments</span></div><div><strong>{d.document_chunks}</strong><span>Indexed passages</span></div><div><strong>{d.cases}</strong><span>General reference / approved cases</span></div></div>
    <dl className="readinesslist"><dt>Provider</dt><dd>{d.provider} · {d.model}</dd><dt>Configuration</dt><dd>{d.configured?'Configured':'API key needed for live generation'}</dd><dt>Connection</dt><dd>{d.connection_check?d.connection_meaning:'Not verified / unavailable'}</dd><dt>Semantic search</dt><dd>{d.dense_enabled?`${d.dense_chunks} dense passages indexed`:'Disabled; using local keyword retrieval'}</dd></dl>
    <p className="notice">{d.generation_note}</p><div className="outcomes"><button className="primary" disabled={busy} onClick={test}>{busy?'Testing provider…':'Test live generation'}</button><button className="secondary" onClick={state.retry}>Refresh readiness</button><button className="secondary" onClick={exportRuns}>Export evaluation runs</button></div>
    {result&&<p className="notice" role="status">{result}</p>}
    <details><summary>Presenter setup</summary><p>Configure OPENROUTER_API_KEY in backend/.env, or set LLM_PROVIDER=ollama with a downloaded local model. Test live generation reloads that configuration. Do not enter a key in a shared issue.</p><p>For semantic retrieval, install the full backend dependencies, run python -m data.seed_loader, set DENSE_RETRIEVAL_ENABLED=true, and restart. The demo also works in clearly labelled reference mode.</p></details>
  </section>
}
