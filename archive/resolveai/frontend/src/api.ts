import { useEffect, useState } from 'react'

const configured = (import.meta.env.VITE_API_BASE || import.meta.env.VITE_API_URL || '')
  .trim()
  .replace(/\/+$/, '')
const base = configured
  ? (configured.startsWith('/') || /^https?:\/\//i.test(configured)
      ? configured
      : 'https://' + configured
    ).replace(/\/api$/, '') + '/api'
  : '/api'

function owner() {
  let key = localStorage.getItem('resolveai.owner')
  if (!key) {
    key = Array.from(crypto.getRandomValues(new Uint8Array(24)), (n) =>
      n.toString(16).padStart(2, '0'),
    ).join('')
    localStorage.setItem('resolveai.owner', key)
  }
  return key
}

export function taKey() {
  return sessionStorage.getItem('resolveai.ta') || ''
}
export function saveTA(key: string) {
  if (key) sessionStorage.setItem('resolveai.ta', key)
  else sessionStorage.removeItem('resolveai.ta')
}

async function request<T>(path: string, data?: unknown, key?: string): Promise<T> {
  const headers: Record<string, string> = { 'X-Lab-Owner': owner() }
  if (key) headers['X-TA-Key'] = key
  if (data !== undefined) headers['Content-Type'] = 'application/json'
  const res = await fetch(base + path, {
    headers,
    method: data === undefined ? 'GET' : 'POST',
    body: data === undefined ? undefined : JSON.stringify(data),
  })
  if (!res.ok) {
    const message = (await res.json().catch(() => ({}))).detail
    throw new Error(
      typeof message === 'string'
        ? message
        : 'The request could not be completed. Check your input and try again.',
    )
  }
  return res.json()
}

export interface Step {
  step_number: number
  instruction: string
  expected: string
  code?: string
  warning?: string
  evidence_ids: string[]
}
export interface Citation {
  id: string
  source: string
  title: string
  url?: string
  relevant_text: string
}
export interface Resolution {
  diagnosis: string
  steps: Step[]
  citations: Citation[]
  warnings: string[]
  llm_provider_used: string
  retrieval_metadata?: { match_reason?: string }
}
export interface Summary {
  issue_id: string
  title: string
  tool: string
  os: string
  status: string
  updated_at: string
}
export interface Issue extends Summary {
  problem_text: string
  error_log: string
  version: string
  guide: string
  editable: boolean
  solution: string
  resolution: Resolution
  activity: { action: string; text: string; at: string }[]
  followup: { ide?: string; terminal?: string; same?: boolean; advice?: string }
}
export interface Guide {
  id: string
  title: string
  patterns: string[]
  diagnosis: string
  tool: string
  url: string
  steps: { instruction: string; code: string; expected: string }[]
}
export interface Fix {
  id: string
  title: string
  solution: string
  tool: string
  os: string
  version: string
}
export interface Reference extends Fix {
  error_code: string
  source_url: string
}
export interface Run {
  response: Resolution
  elapsed_ms: number
}
export const api = {
  overview: () => request<{ guides: number; cases: number; approved: number }>('/lab/overview'),
  create: (problem: string, operating_system: string, version: string) =>
    request<Issue>('/issues', { problem, operating_system, version }),
  mine: () => request<Summary[]>('/issues'),
  issue: (id: string) => request<Issue>('/issues/' + encodeURIComponent(id)),
  action: (id: string, action: string, text: string) =>
    request<Issue>('/issues/' + id + '/actions', { action, text }),
  paths: (id: string, ide: string, terminal: string) =>
    request<Issue>('/issues/' + id + '/interpreter', { ide, terminal }),
  guides: () => request<Guide[]>('/lab/guides'),
  fixes: () => request<Fix[]>('/lab/fixes'),
  references: () => request<Reference[]>('/lab/references'),
  queue: (key: string) => request<Summary[]>('/lab/review', undefined, key),
  approve: (id: string, title: string, solution: string) =>
    request('/lab/review/' + id, { title, solution }, taKey()),
  evaluate: (problem: string, mode: string, provider: string) =>
    request<Run>('/lab/evaluate?' + new URLSearchParams({ mode, provider }), { problem }, taKey()),
}

export function useData<T>(get: () => Promise<T>, identity = '') {
  const [state, set] = useState<{ data?: T; error?: string }>({})
  const [revision, reload] = useState(0)
  useEffect(() => {
    let current = true
    set({})
    get()
      .then((data) => {
        if (current) set({ data })
      })
      .catch((e) => {
        if (current) set({ error: e.message })
      })
    return () => {
      current = false
    }
    // The identity includes every input to the request.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [identity, revision])
  return { ...state, retry: () => reload((n) => n + 1), update: (data: T) => set({ data }) }
}
