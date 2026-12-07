import type { ServerStatus } from '../hooks/useServerStatus'
import { describeStatus } from '../lib/serverStatus'

export function ServerStatusBadge({ status }: { status: ServerStatus }) {
  const { tone, label, detail } = describeStatus(status)
  return (
    <span className={`status-badge status-${tone}`} title={detail} data-testid="server-status">
      <span className="status-dot" aria-hidden="true" />
      <span>{label}</span>
      <span className="visually-hidden">. {detail}</span>
    </span>
  )
}
