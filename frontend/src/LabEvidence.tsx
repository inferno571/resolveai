import type { Passage } from './api'

export default function LabEvidence({passages}: {passages?: Passage[] | null}) {
  if (!passages) return null
  return <section className="panel stack"><h2>Sources matched to your report</h2>
    {passages.length ? passages.map(p => <details key={p.id} className="original">
      <summary>{p.publisher} · {p.section}</summary><small>{p.version}</small><p>{p.text}</p>
      <a className="inline" href={p.url} target="_blank" rel="noreferrer">Open original reference</a>
    </details>) : <p>No indexed passage in this workspace matched the report.</p>}
  </section>
}
