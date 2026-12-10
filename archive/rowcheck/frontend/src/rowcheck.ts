const configured = (import.meta.env.VITE_API_BASE || import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')
const origin = configured && !configured.startsWith('/') && !/^https?:\/\//i.test(configured)
  ? 'https://' + configured : configured
const api = origin.replace(/\/api$/, '') + '/api'

export interface Citation { id: string; source: string; section: string; note: string; url: string }
export interface Finding {
  id: string; title: string; detail: string; action: string; blocking: boolean; lines: number[]; citation: Citation
}
export interface Report {
  rows: number | null; columns: number | null; delimiter: string | null; complete: boolean
  can_export: boolean; preview: { line: number; cells: string[]; width: number }[]; findings: Finding[]
}
export interface Source { id: string; publisher: string; title: string; subtitle: string; url: string }
export interface Sources { sources: Source[]; model_available: boolean }
export interface Answer { mode: string; citations: Citation[] }

export async function request(path: string, init?: RequestInit) {
  let response: Response
  try { response = await fetch(api + path, init) }
  catch { throw new Error('Could not reach the checker. Check that the launcher is running.') }
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(typeof error.detail === 'string' ? error.detail : 'The request failed. Please try again.')
  }
  return response
}

export const examples = [
  { name: 'orders.csv', label: 'Find a broken row', text: 'order_id,customer,city,total\r\n1001,Aisha,Delhi,850\r\n1002,Karan,Mumbai,1200\r\n1003,Meera,Pune, West,640\r\n1004,Rohan,Chennai,950\r\n' },
  { name: 'inventory.csv', label: 'Fix an import format', text: '\uFEFFsku;item;stock\r\nA01;Notebook;24\r\nA02;Pencil;150\r\nA03;"Folder, blue";12\r\n' },
]
