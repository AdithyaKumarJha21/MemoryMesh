export type Health = { service: string; version: string; status: string }
export type Capability = { status: string; detail: string }
export type Readiness = {
  service: string; status: string; configuration: Capability; ai_runtime: Capability; models: Capability; memory_engine: Capability
}

const baseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api/v1'

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, { headers: { Accept: 'application/json' }, signal })
  if (!response.ok) throw new Error(`Backend returned HTTP ${response.status}`)
  return response.json() as Promise<T>
}

export const api = {
  health: (signal?: AbortSignal) => getJson<Health>('/health', signal),
  readiness: (signal?: AbortSignal) => getJson<Readiness>('/ready', signal),
}
