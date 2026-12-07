import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, analyzeImage } from '../api/client'
import type { AnalysisResult } from '../api/types'
import { ACCEPTED_TYPES, MAX_UPLOAD_BYTES } from '../api/types'

/** Give up waiting after this long. The server may still be working; we just stop listening. */
export const ANALYSIS_TIMEOUT_MS = 120_000

export type AnalysisFailure = { message: string; kind: string; retryAfterSeconds?: number }

export type AnalysisState =
  | { phase: 'empty' }
  | { phase: 'selected'; file: File }
  | { phase: 'running'; file: File; startedAt: number; includeVlm: boolean }
  | { phase: 'done'; file: File; result: AnalysisResult; roundTripMs: number }
  | { phase: 'error'; file: File; failure: AnalysisFailure }
  | { phase: 'stopped'; file: File; reason: 'cancelled' | 'timeout' }

export function validateFile(file: File): string | null {
  if (!ACCEPTED_TYPES.includes(file.type)) return 'Choose a PNG, JPEG or WebP image.'
  if (file.size > MAX_UPLOAD_BYTES) return 'The image must be 20 MB or smaller.'
  if (file.size === 0) return 'That file is empty.'
  return null
}

/**
 * One analysis at a time, and only the latest request may update the screen.
 *
 * Every request gets an id. Selecting a new file, clearing, cancelling or a timeout aborts the
 * fetch AND advances the id, so a response that still arrives for an older request is ignored
 * instead of being shown next to a different image (the stale-response bug fixed in v1.1).
 */
export function useAnalysis() {
  const [state, setState] = useState<AnalysisState>({ phase: 'empty' })
  const [inputError, setInputError] = useState<string | null>(null)
  const requestId = useRef(0)
  const controller = useRef<AbortController | null>(null)

  const abortCurrent = useCallback(() => {
    if (!controller.current) return
    controller.current.abort()
    controller.current = null
    requestId.current += 1
  }, [])

  useEffect(() => () => abortCurrent(), [abortCurrent])

  const selectFile = useCallback((file: File | undefined) => {
    if (!file) return
    const problem = validateFile(file)
    if (problem) { setInputError(problem); return }
    abortCurrent()
    setInputError(null)
    setState({ phase: 'selected', file })
  }, [abortCurrent])

  const clear = useCallback(() => {
    abortCurrent()
    setInputError(null)
    setState({ phase: 'empty' })
  }, [abortCurrent])

  const cancel = useCallback(() => {
    if (state.phase !== 'running') return
    abortCurrent()
    setState({ phase: 'stopped', file: state.file, reason: 'cancelled' })
  }, [state, abortCurrent])

  const start = useCallback(async (includeVlm: boolean) => {
    if (state.phase === 'empty' || state.phase === 'running') return // ignore repeated submits
    const file = state.file
    const id = ++requestId.current
    const abort = new AbortController()
    controller.current = abort
    const startedAt = performance.now()
    const timer = window.setTimeout(() => {
      if (requestId.current !== id) return
      abortCurrent()
      setState({ phase: 'stopped', file, reason: 'timeout' })
    }, ANALYSIS_TIMEOUT_MS)
    setInputError(null)
    setState({ phase: 'running', file, startedAt, includeVlm })
    try {
      const result = await analyzeImage(file, includeVlm, abort.signal)
      if (requestId.current !== id) return // superseded: never show a result for another image
      setState({ phase: 'done', file, result, roundTripMs: performance.now() - startedAt })
    } catch (error) {
      if (requestId.current !== id || abort.signal.aborted) return // state already set by whoever aborted
      const failure: AnalysisFailure = error instanceof ApiError
        ? { message: error.message, kind: error.kind, retryAfterSeconds: error.retryAfterSeconds }
        : { message: 'The analysis failed unexpectedly.', kind: 'unknown' }
      setState({ phase: 'error', file, failure })
    } finally {
      window.clearTimeout(timer)
      if (requestId.current === id) controller.current = null
    }
  }, [state, abortCurrent])

  return { state, inputError, selectFile, clear, cancel, start }
}
