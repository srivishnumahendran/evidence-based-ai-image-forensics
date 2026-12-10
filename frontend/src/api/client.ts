import type { AnalysisResult, ServerHealth } from './types'

// Relative URLs keep the app working under any path prefix (e.g. a reverse-proxy sub-path).
const ANALYZE_URL = 'api/analyze'
const HEALTH_URL = 'api/health'

export type ApiErrorKind = 'http' | 'busy' | 'rate-limited' | 'network' | 'invalid-response'

export class ApiError extends Error {
  readonly kind: ApiErrorKind
  readonly status?: number
  readonly retryAfterSeconds?: number

  constructor(message: string, kind: ApiErrorKind, status?: number, retryAfterSeconds?: number) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = status
    this.retryAfterSeconds = retryAfterSeconds
  }
}

async function errorFromResponse(response: Response): Promise<ApiError> {
  let detail = `The server returned HTTP ${response.status}.`
  try {
    const parsed = await response.json()
    if (typeof parsed?.detail === 'string') detail = parsed.detail
  } catch {
    /* A proxy error page may not be JSON. */
  }
  const retry = Number(response.headers.get('Retry-After'))
  const retryAfter = Number.isFinite(retry) && retry > 0 ? retry : undefined
  if (response.status === 429) {
    const kind = /busy/i.test(detail) ? 'busy' : 'rate-limited'
    return new ApiError(detail, kind, 429, retryAfter)
  }
  return new ApiError(detail, 'http', response.status, retryAfter)
}

function isAnalysisResult(data: unknown): data is AnalysisResult {
  const d = data as Partial<AnalysisResult> | null
  return !!d && typeof d.verdict === 'string' && typeof d.ai_probability === 'number' &&
    Array.isArray(d.artifact_scores) && typeof d.evidence_image === 'string' && typeof d.report === 'string'
}

/** POST one image. Abort `signal` to stop waiting; the server may still finish the work. */
export async function analyzeImage(file: File, includeVlm: boolean, signal: AbortSignal): Promise<AnalysisResult> {
  const form = new FormData()
  form.append('file', file)
  form.append('include_vlm', String(includeVlm))
  let response: Response
  try {
    response = await fetch(ANALYZE_URL, { method: 'POST', body: form, signal })
  } catch (error) {
    if (signal.aborted) throw error
    throw new ApiError('Could not reach the server. Check your connection and try again.', 'network')
  }
  if (!response.ok) throw await errorFromResponse(response)
  const data: unknown = await response.json()
  if (!isAnalysisResult(data)) throw new ApiError('The server returned an incomplete analysis.', 'invalid-response')
  return data
}

export async function fetchHealth(signal?: AbortSignal): Promise<ServerHealth> {
  const response = await fetch(HEALTH_URL, { signal, cache: 'no-store' })
  if (!response.ok) throw await errorFromResponse(response)
  return response.json()
}
