import type { ServerStatus } from '../hooks/useServerStatus'

/** Human-readable server state for the header badge. */
export function describeStatus(status: ServerStatus): { tone: 'ok' | 'wait' | 'bad'; label: string; detail: string } {
  if (status.kind === 'checking') return { tone: 'wait', label: 'Checking server', detail: 'Contacting the analysis server.' }
  if (status.kind === 'unreachable') return { tone: 'bad', label: 'Server unreachable', detail: 'The analysis server did not respond. Retrying automatically.' }
  const { readiness, device } = status.health
  const where = (device ?? 'cpu').toUpperCase()
  switch (readiness) {
    case 'ready': return { tone: 'ok', label: `Ready · ${where}`, detail: `Models loaded on ${where}; a test inference has succeeded.` }
    case 'warming_up': return { tone: 'wait', label: 'Loading models', detail: 'The server is loading the models. Analyses will start shortly.' }
    case 'failed': return { tone: 'bad', label: 'Model start-up failed', detail: 'The models failed to load. Analyses are unlikely to succeed.' }
    default: return { tone: 'wait', label: `Online · ${where}`, detail: 'Models load on the first analysis, which will take longer.' }
  }
}
