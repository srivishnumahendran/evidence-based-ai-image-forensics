import { useEffect, useState } from 'react'
import { fetchHealth } from '../api/client'
import type { ServerHealth } from '../api/types'

export type ServerStatus =
  | { kind: 'checking' }
  | { kind: 'unreachable' }
  | { kind: 'online'; health: ServerHealth }

/** Polls /api/health: every 5 s until the models are ready, then every 60 s. */
export function useServerStatus(refreshKey: unknown = null): ServerStatus {
  const [status, setStatus] = useState<ServerStatus>({ kind: 'checking' })

  useEffect(() => {
    let cancelled = false
    let timer: number | undefined
    const controller = new AbortController()
    async function poll() {
      let delay = 60_000
      try {
        const health = await fetchHealth(controller.signal)
        if (cancelled) return
        setStatus({ kind: 'online', health })
        if (health.readiness !== 'ready') delay = 5_000
      } catch {
        if (cancelled) return
        setStatus({ kind: 'unreachable' })
        delay = 10_000
      }
      timer = window.setTimeout(poll, delay)
    }
    poll()
    return () => { cancelled = true; controller.abort(); window.clearTimeout(timer) }
  }, [refreshKey])

  return status
}
