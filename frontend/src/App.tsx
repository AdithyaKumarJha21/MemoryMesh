import { useCallback, useEffect, useState } from 'react'
import { api, type Health, type Readiness } from './services/api'

type Connection = 'loading' | 'connected' | 'unavailable'
const navigation = ['Overview', 'Memory Explorer', 'Conflict Center', 'Memory Graph', 'Timeline', 'Query Playground', 'Sources']

export default function App() {
  const [connection, setConnection] = useState<Connection>('loading')
  const [health, setHealth] = useState<Health | null>(null)
  const [readiness, setReadiness] = useState<Readiness | null>(null)
  const [error, setError] = useState<string | null>(null)

  const checkBackend = useCallback(async () => {
    setConnection('loading'); setError(null)
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    try {
      const [nextHealth, nextReadiness] = await Promise.all([api.health(controller.signal), api.readiness(controller.signal)])
      setHealth(nextHealth); setReadiness(nextReadiness); setConnection('connected')
    } catch (cause) {
      setConnection('unavailable'); setHealth(null); setReadiness(null)
      setError(cause instanceof Error && cause.name === 'AbortError' ? 'Backend request timed out after 5 seconds.' : cause instanceof Error ? cause.message : 'Unable to contact the backend.')
    } finally { window.clearTimeout(timeout) }
  }, [])

  useEffect(() => { void checkBackend() }, [checkBackend])
  const label = connection === 'connected' ? 'Backend connected' : connection === 'loading' ? 'Checking backend' : 'Backend unavailable'

  return <main className="min-h-screen bg-slate-950 text-slate-100">
    <div className="mx-auto max-w-6xl px-6 py-10">
      <header className="mb-10 flex flex-col gap-5 border-b border-slate-800 pb-8 md:flex-row md:items-end md:justify-between">
        <div><p className="mb-2 text-sm font-semibold tracking-[0.22em] text-cyan-300">MEMORYMESH</p><h1 className="text-4xl font-bold tracking-tight">Memory that evolves responsibly.</h1><p className="mt-3 max-w-2xl text-slate-400">Conflict-aware long-term memory infrastructure for AI applications.</p></div>
        <span className={`w-fit rounded-full px-3 py-1 text-sm font-medium ${connection === 'connected' ? 'bg-emerald-400/15 text-emerald-300' : connection === 'loading' ? 'bg-amber-400/15 text-amber-300' : 'bg-rose-400/15 text-rose-300'}`}>{label}</span>
      </header>
      <nav aria-label="Application sections" className="mb-8 flex flex-wrap gap-2">{navigation.map((item) => <button key={item} className={`rounded-lg px-3 py-2 text-sm ${item === 'Overview' ? 'bg-cyan-400 text-slate-950' : 'bg-slate-900 text-slate-300'}`} disabled={item !== 'Overview'} title={item === 'Overview' ? undefined : 'Planned for a later batch'}>{item}</button>)}</nav>
      <section className="grid gap-5 md:grid-cols-2">
        <article className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6"><h2 className="text-lg font-semibold">Development stage</h2><p className="mt-3 text-slate-300">Batch 02 foundation. The memory schema, ingestion, conflict resolution, graph, and timeline are intentionally not implemented yet.</p></article>
        <article className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6"><h2 className="text-lg font-semibold">Backend connection</h2>{connection === 'loading' && <p className="mt-3 text-slate-400">Requesting health and readiness status…</p>}{connection === 'unavailable' && <><p className="mt-3 text-rose-300">{error}</p><button onClick={() => void checkBackend()} className="mt-4 rounded-lg bg-cyan-400 px-4 py-2 font-semibold text-slate-950">Retry</button></>}{health && <p className="mt-3 text-emerald-300">{health.service} {health.version} is {health.status}.</p>}</article>
      </section>
      {readiness && <section className="mt-5 rounded-2xl border border-slate-800 bg-slate-900/60 p-6"><h2 className="text-lg font-semibold">System information</h2><div className="mt-4 grid gap-3 md:grid-cols-2">{Object.entries({ Configuration: readiness.configuration, 'AI runtime': readiness.ai_runtime, Models: readiness.models, 'Memory engine': readiness.memory_engine }).map(([name, capability]) => <div key={name} className="rounded-lg bg-slate-950 p-4"><p className="font-medium text-cyan-300">{name}: {capability.status}</p><p className="mt-1 text-sm text-slate-400">{capability.detail}</p></div>)}</div></section>}
    </div>
  </main>
}
