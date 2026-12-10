import { useRef, useState } from 'react'
import { ArrowDownToLine, ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, Check, ChevronDown, CircleAlert, FileSpreadsheet, FileUp, FolderOpen, Grid2X2, LoaderCircle, ScanLine, Wrench } from 'lucide-react'
import References from './References'
import { examples, request } from './rowcheck'
import type { Report } from './rowcheck'

function FileMark() {
  return <div className="file-art" aria-hidden="true"><div className="sheet back"/><div className="sheet front">
    <div className="sheet-heading"/><div className="sheet-grid"/><b>.csv</b></div></div>
}

export default function App() {
  const [view, setView] = useState<'check' | 'sources'>('check')
  const [file, setFile] = useState<File | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [dialect, setDialect] = useState('auto')
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [downloading, setDownloading] = useState(false)
  const [error, setError] = useState('')
  const picker = useRef<HTMLInputElement>(null)
  const version = useRef(0)

  async function inspect(next: File, separator = 'auto') {
    const id = ++version.current
    setFile(next); setDialect(separator); setReport(null); setError(''); setBusy(true); setDrag(false)
    try {
      if (next.size > 2 * 1024 * 1024) throw new Error('Choose a file of 2 MiB or less.')
      const res = await request('/inspect?dialect=' + separator, { method: 'POST', body: next })
      const result: Report = await res.json()
      if (id === version.current) setReport(result)
    } catch (err) { if (id === version.current) setError((err as Error).message) }
    finally { if (id === version.current) setBusy(false) }
  }
  function reset() {
    version.current++
    setFile(null); setReport(null); setBusy(false); setError(''); setDialect('auto')
  }
  async function download() {
    if (!file || !report?.can_export) return
    setDownloading(true); setError('')
    try {
      const res = await request('/normalize?dialect=' + dialect, { method: 'POST', body: file })
      const url = URL.createObjectURL(await res.blob())
      const link = document.createElement('a')
      link.href = url; link.download = file.name.replace(/\.[^.]+$/, '') + '-corrected.csv'
      link.click(); setTimeout(() => URL.revokeObjectURL(url), 1200)
    } catch (err) { setError((err as Error).message) }
    finally { setDownloading(false) }
  }
  const blockers = report?.findings.filter(f => f.blocking).length || 0
  return <>
    <header><div className="wrap header-inner"><button className="brand" onClick={() => setView('check')} aria-label="Rowcheck file inspector">
      <span className="brand-icon"><Grid2X2 size={19}/></span>Rowcheck</button>
      <nav aria-label="Workspace"><button className={view === 'check' ? 'active' : ''} aria-current={view === 'check' ? 'page' : undefined} onClick={() => setView('check')}><ScanLine/>Inspector</button>
        <button className={view === 'sources' ? 'active' : ''} aria-current={view === 'sources' ? 'page' : undefined} onClick={() => setView('sources')}><BookOpen/>Sources</button></nav>
    </div></header>
    <main className="wrap">
    {view === 'sources' ? <References/> : <>
      <input className="visually-hidden" tabIndex={-1} type="file" ref={picker} aria-label="CSV file" accept=".csv,.tsv,.txt,text/csv,text/tab-separated-values"
        onChange={e => { const selected = e.target.files?.[0]; if (selected) void inspect(selected); e.target.value = '' }}/>
      {!file ? <>
        <div className="intro"><h1>CSV import checker<span>.</span></h1><p className="lead">Find the row that breaks your import. Fix simple formatting issues in one pass.</p></div>
        <section className={'dropzone' + (drag ? ' drag' : '')} aria-label="CSV upload"
          onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget as Node)) setDrag(false) }}
          onDrop={e => { e.preventDefault(); setDrag(false); const dropped = e.dataTransfer.files[0]; if (dropped) void inspect(dropped) }}>
          <FileMark/><h2>{drag ? 'Drop to inspect' : 'Drop your CSV here'}</h2>
          <p>UTF-8 · First row contains column names · Up to 2 MiB</p>
          <button className="primary" onClick={() => picker.current?.click()}><FolderOpen size={17}/> Choose file</button>
        </section>
        <div className="section-label"><h2>Try a sample</h2></div>
        <div className="examples">{examples.map((sample, i) => <button key={sample.name} onClick={() => void inspect(new File([sample.text], sample.name, { type: 'text/csv' }))}>
          <span className={'sample-icon color-' + i}><FileSpreadsheet size={23}/></span><span><strong>{sample.name}</strong><small>{sample.label}</small></span><ArrowRight size={18}/></button>)}</div>
      </> : <>
        <button className="backlink" disabled={downloading} onClick={reset}><ArrowLeft size={15}/> Check another file</button>
        <div className="result-heading"><div><h1>{file.name}</h1>
          <p className="lead">{busy ? 'Reading the file…' : !report ? 'Could not inspect this file.' : blockers ? 'Review the marked issues before importing.' : report.can_export ? 'A corrected copy is available.' : 'Passed all structural checks.'}</p></div>
          {report?.can_export && <button className="primary" disabled={downloading} onClick={() => void download()}><ArrowDownToLine size={17}/>{downloading ? 'Preparing…' : 'Download corrected CSV'}</button>}
        </div>
        {busy && <p className="loading" role="status"><LoaderCircle size={20}/> Checking records…</p>}
        {error && <div className="error" role="alert">{error} <button onClick={() => void inspect(file, dialect)}>Retry</button></div>}
        {report && <>
          <div className="metrics"><div><small>Data rows</small><strong>{report.rows?.toLocaleString() ?? '—'}</strong></div><div><small>Columns</small><strong>{report.columns ?? '—'}</strong></div>
            <label><small>Input separator</small><select aria-label="Input separator" disabled={downloading} value={dialect} onChange={e => void inspect(file, e.target.value)}>
              <option value="auto">Auto{report.delimiter ? ' · ' + report.delimiter : ''}</option>{['comma','semicolon','tab','pipe'].map(d => <option key={d} value={d}>{d}</option>)}</select></label></div>
          <div className="section-label"><h2>Findings</h2><span>{report.findings.length} recorded</span></div>
          {!report.findings.length && <div className="clean"><Check size={19}/> Rows, headers and encoding passed the import checks.</div>}
          <div className="findings">{report.findings.map(f => <article key={f.id}><span className={f.blocking ? 'finding-icon warn' : 'finding-icon fix'}>{f.blocking ? <CircleAlert size={18}/> : <Wrench size={17}/>}</span>
            <div><h3>{f.title}</h3><p>{f.detail}</p><p className="action">{f.action}</p>
            {f.lines.length > 1 && <small>Example lines · {f.lines.join(', ')}</small>}
            <details><summary><BookOpen size={13}/>{f.citation.source} · {f.citation.section}<ChevronDown size={13}/></summary>
            <p>{f.citation.note} <a className="inline-link" target="_blank" rel="noreferrer" href={f.citation.url}>Read source <ArrowUpRight size={13}/></a></p></details></div>
          </article>)}</div>
          {!!report.preview.length && <><div className="section-label"><h2>File preview</h2><span>First {report.preview.length} records · up to 12 fields</span></div>
            <div className="table-scroll"><table><thead><tr><th>Line</th>{Array.from({ length: Math.max(...report.preview.map(r => r.cells.length)) }, (_, i) =>
              <th key={i}>{report.preview[0].cells[i] || '—'}</th>)}</tr></thead><tbody>{report.preview.slice(1).map(row =>
              <tr key={row.line} className={row.width !== report.columns ? 'badrow' : ''}><th>{row.line}</th>{row.cells.map((cell, i) => <td key={i}>{cell || <span className="empty">empty</span>}</td>)}</tr>)}</tbody></table></div></>}
        </>}
      </>}
      <footer><FileUp size={14}/><span>Import target</span> UTF-8, comma-separated CSV with a header</footer>
    </>}
    </main>
  </>
}
