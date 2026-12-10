import type { ReactNode } from 'react'
import type {Passage} from './api'

export interface AgentCheck {
  id: string
  title: string
  reads: string
  command: string
}

export interface CheckResult {
  lab_passages?: Passage[]
  observation: string
  next: string
  interpretation?: string
  model_used?: string
  review_error?: string
}

export default function CheckPermission({check, busy, onAllow, onDecline, children}: {
  check: AgentCheck
  busy: boolean
  onAllow: () => void
  onDecline: () => void
  children?: ReactNode
}) {
  return <section className="panel stack reviewform" aria-label="Check permission">
    <h2>Allow ResolveAI to check {check.title.toLowerCase()}?</h2>
    <p>{check.reads} This check reads from your PC without changing its settings.</p>
    {check.command && <details className="original"><summary>View PowerShell command</summary><pre>{check.command}</pre></details>}
    {children}
    <div className="meta"><button type="button" className="primary" disabled={busy} onClick={onAllow}>Allow</button>
      <button type="button" className="secondary" disabled={busy} onClick={onDecline}>Decline</button></div>
    {busy && <small role="status">Checking your PC…</small>}
  </section>
}

