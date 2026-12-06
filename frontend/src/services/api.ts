export type Capability = { status: string; detail: string }
export type Health = { service: string; version: string; status: string }
export type Readiness = { service: string; status: string; configuration: Capability; database: Capability; ai_runtime: Capability; models: Capability; memory_engine: Capability }
export type Stats = { status: string; memories?: number; active_memories?: number; conflicts?: number; open_conflicts?: number; entities?: number; sources?: number; reason?: string }
export type Memory = { id: string; statement: string; workspace_id: string; entity_id: string; predicate?: string; object_value?: string; context: Record<string, unknown>; status: string; valid_from?: string; valid_until?: string; version?: number; temporal_state?: string; explanation?: string; confidence?: string }
export type QueryResult = { results: Memory[]; warnings: string[]; as_of: string; explanation: string }
export type Provenance = { memory: Record<string, unknown>; sources: Source[]; evidence: Array<Record<string, unknown>>; decisions: Array<Record<string, unknown>>; relationships: Array<Record<string, unknown>>; supporting_memories: string[]; refining_memories: string[]; conflicts: Array<Record<string, unknown>>; confidence: string; warnings: string[] }
export type Source = { id: string; name: string; source_type: string; reference?: string; verification_status: string; declared_reliability?: number }
export type Conflict = { id: string; memory_a_id: string; memory_b_id: string; type: string; status: string; metadata?: Record<string, unknown> }
export type Proposal = { proposal_id: string; incoming_memory_id: string; action: string; fingerprint: string; created_at: string }
export type Graph = { nodes: Array<{ id: string; label: string; type: string; status?: string; metadata: Record<string, unknown> }>; edges: Array<{ id: string; source: string; target: string; type: string; metadata?: Record<string, unknown> }> }
export type PipelineResult = Record<string, unknown> & { incoming_memory_id?: string; proposed_action?: string; executed_action?: string; execution_status?: string; authorization_outcome?: string; review_required?: boolean; warnings?: string[]; reason_codes?: string[]; model_availability?: Record<string, boolean> }

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1'

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, { ...init, headers: { Accept: 'application/json', ...(init.body ? { 'Content-Type': 'application/json' } : {}), ...(init.headers ?? {}) } })
  const body = await response.json().catch(() => ({})) as { detail?: string; message?: string }
  if (!response.ok) throw new Error(body.detail ?? body.message ?? `Backend returned HTTP ${response.status}`)
  return body as T
}

const qs = (params: Record<string, string | number | undefined>) => {
  const values = Object.entries(params).filter(([, value]) => value !== undefined && value !== '').map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
  return values.length ? `?${values.join('&')}` : ''
}

export const api = {
  health: (signal?: AbortSignal) => request<Health>('/health', { signal }),
  readiness: (signal?: AbortSignal) => request<Readiness>('/ready', { signal }),
  stats: () => request<Stats>('/dashboard/stats'),
  memories: (params: Record<string, string | number | undefined> = {}) => request<{ items: Memory[]; limit: number; offset: number }>(`/memories${qs(params)}`),
  memory: (id: string) => request<Memory>(`/memories/${encodeURIComponent(id)}`),
  history: (id: string) => request<{ memory_id: string; versions: Array<Record<string, unknown>> }>(`/memories/${encodeURIComponent(id)}/history`),
  provenance: (id: string) => request<Provenance>(`/memories/${encodeURIComponent(id)}/provenance`),
  ingest: (payload: Record<string, unknown>) => request<PipelineResult>('/memories', { method: 'POST', body: JSON.stringify(payload) }),
  query: (payload: Record<string, unknown>) => request<QueryResult>('/query', { method: 'POST', body: JSON.stringify(payload) }),
  conflicts: (params: Record<string, string | number | undefined> = {}) => request<{ items: Conflict[] }>(`/conflicts${qs(params)}`),
  conflict: (id: string) => request<Conflict>(`/conflicts/${encodeURIComponent(id)}`),
  proposals: (params: Record<string, string | number | undefined> = {}) => request<{ items: Proposal[] }>(`/proposals${qs(params)}`),
  review: (id: string, payload: Record<string, unknown>, token: string) => request<PipelineResult>(`/proposals/${encodeURIComponent(id)}/review`, { method: 'POST', headers: { 'X-Local-Review-Token': token }, body: JSON.stringify(payload) }),
  graph: (params: Record<string, string | number | undefined> = {}) => request<Graph>(`/graph${qs(params)}`),
  timeline: (params: Record<string, string | number | undefined>) => request<Record<string, unknown>>(`/timeline${qs(params)}`),
  sources: () => request<{ items: Source[] }>('/sources'),
  source: (id: string) => request<Record<string, unknown>>(`/sources/${encodeURIComponent(id)}`),
  evaluation: () => request<Record<string, unknown>>('/evaluation/results'),
}
