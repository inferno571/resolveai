const launch = /^#desktop=([A-Za-z0-9_-]{32,})$/.exec(location.hash)
if (launch && location.hostname === '127.0.0.1') {
  sessionStorage.setItem('resolveai.session',launch[1])
  history.replaceState(null,'','#diagnose')
}
const session = location.hostname === '127.0.0.1' && sessionStorage.getItem('resolveai.session')
export const desktop = Boolean(session)
const base = (session ? '/api' : import.meta.env.VITE_API_BASE || import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')
const root = base.startsWith('/') || /^https?:\/\//.test(base) ? base : 'https://' + base
const api = root.endsWith('/api') ? root : root + '/api'

export interface Passage { id: string; section: string; publisher: string; version: string; text: string; url: string }
export interface Step { instruction: string; code: string; expected: string; evidence: string; reference: string; url: string; passages: Passage[] }
export interface Guide { id: string; tool: string; title: string; diagnosis: string; steps: Step[] }
interface LabCase { observed: string; outcome: string }
export type Diagnosis = {model_used?: string; model_error?: string; lab_passages?: Passage[] | null} & ({ guide: null; title?: string; message: string } | { guide: Guide; mode: string; matched_line: string; case_key: string; related_case: LabCase | null })
export interface Catalog { guide_count: number; model_available: boolean; openrouter_model: string; passage_count: number; documents: {title: string; url: string; publisher: string; version: string; passages: number; workspace:string; summary:string}[] }

export async function request<T>(path: string, body?: Record<string, unknown>): Promise<T> {
  let res: Response
  try {
    const headers = new Headers()
    if(session) headers.set('X-ResolveAI-Session',session)
    if(body) headers.set('Content-Type','application/json')
    res = await fetch(api + path,{method:body ? 'POST' : 'GET',headers,body:body ? JSON.stringify(body) : undefined})
  } catch { throw new Error('Could not reach ResolveAI. Check that the launcher is running.') }
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'The request failed. Try again.')
  return res.json()
}
