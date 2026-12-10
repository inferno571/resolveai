import { ArrowRight, ArrowUpRight, Check, Clipboard, Terminal } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { Summary } from './api'

const statusLabel: Record<string, string> = {
  suggested: 'Suggested',
  worked: 'Worked for me',
  needs_ta: 'Awaiting TA',
  approved: 'TA approved',
  archived: 'Archived',
}
export function Status({ value }: { value: string }) {
  return (
    <span className={'status ' + value}>
      <i />
      {statusLabel[value] || value}
    </span>
  )
}
export function Code({ value }: { value: string }) {
  const [message, setMessage] = useState('')
  return (
    <div className="code">
      <pre>{value}</pre>
      <button
        type="button"
        title="Copy command"
        aria-label="Copy command"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(value)
            setMessage('Copied')
          } catch {
            setMessage('Select the command to copy')
          }
          setTimeout(() => setMessage(''), 2200)
        }}
      >
        {message ? (
          <>
            <Check size={14} />
            {message}
          </>
        ) : (
          <Clipboard size={15} />
        )}
      </button>
    </div>
  )
}
export function State({ error, retry }: { error?: string; retry: () => void }) {
  return (
    <div className={'notice ' + (error ? 'error' : '')} role="status">
      {error ? (
        <>
          {error}{' '}
          <button className="textbutton" onClick={retry}>
            Retry
          </button>
        </>
      ) : (
        'Loading workspace…'
      )}
    </div>
  )
}
export function SourceLink({ url }: { url?: string }) {
  return url && /^https?:\/\//i.test(url) ? (
    <a className="inline" href={url} target="_blank" rel="noreferrer">
      Open reference <ArrowUpRight size={13} />
    </a>
  ) : null
}
export function IssueList({ items }: { items: Summary[] }) {
  return (
    <div className="list">
      {items.map((i) => (
        <Link className="listrow" to={'/resolve/' + i.issue_id} key={i.issue_id}>
          <span className="listicon">
            <Terminal size={18} />
          </span>
          <div className="grow">
            <strong>{i.title}</strong>
            <small>{[i.tool, i.os, i.updated_at?.slice(0, 10)].filter(Boolean).join(' · ')}</small>
          </div>
          <Status value={i.status} />
          <ArrowRight size={16} />
        </Link>
      ))}
    </div>
  )
}
