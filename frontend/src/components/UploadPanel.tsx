import { useEffect, useRef, useState } from 'react'
import type { DragEvent } from 'react'
import { ImageUp, LoaderCircle, ScanSearch, Square, TriangleAlert, X } from 'lucide-react'
import type { AnalysisState } from '../hooks/useAnalysis'
import { ANALYSIS_TIMEOUT_MS } from '../hooks/useAnalysis'
import type { ServerStatus } from '../hooks/useServerStatus'
import { megabytes } from '../lib/format'

type Props = {
  state: AnalysisState
  inputError: string | null
  preview: string | null
  status: ServerStatus
  includeVlm: boolean
  onIncludeVlm: (value: boolean) => void
  onSelect: (file: File | undefined) => void
  onAnalyse: () => void
  onCancel: () => void
  onClear: () => void
}

/** Real elapsed time since the request started (no simulated progress). */
function useElapsedSeconds(startedAt: number | null) {
  const [now, setNow] = useState(() => performance.now())
  useEffect(() => {
    if (startedAt === null) return
    const timer = window.setInterval(() => setNow(performance.now()), 1000)
    return () => window.clearInterval(timer)
  }, [startedAt])
  return startedAt === null ? 0 : Math.max(0, Math.floor((now - startedAt) / 1000))
}

function StatusMessage({ state, elapsed }: { state: AnalysisState; elapsed: number }) {
  if (state.phase === 'running') {
    return (
      <p className="run-status" data-testid="run-status">
        <LoaderCircle className="spin" size={16} aria-hidden="true" />
        Uploading and analysing on the server · {elapsed} s elapsed
      </p>
    )
  }
  if (state.phase === 'stopped') {
    const text = state.reason === 'timeout'
      ? `No response after ${ANALYSIS_TIMEOUT_MS / 1000} s, so your browser stopped waiting. The server may still be processing the image; try again in a moment.`
      : 'You stopped waiting for this result. The server may still finish analysing the image, but that result will not be shown. Select Analyse to request it again.'
    return <p className="notice notice-neutral" data-testid="run-stopped">{text}</p>
  }
  if (state.phase === 'error') {
    const { message, retryAfterSeconds } = state.failure
    return (
      <p className="notice notice-error" role="alert" data-testid="run-error">
        <TriangleAlert size={16} aria-hidden="true" />
        <span>{message}{retryAfterSeconds ? ` Try again in about ${retryAfterSeconds} s.` : ''}</span>
      </p>
    )
  }
  return null
}

export function UploadPanel(props: Props) {
  const { state, inputError, preview, status, includeVlm, onIncludeVlm, onSelect, onAnalyse, onCancel, onClear } = props
  const input = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const running = state.phase === 'running'
  const file = state.phase === 'empty' ? null : state.file
  const elapsed = useElapsedSeconds(running ? state.startedAt : null)
  const vlmAvailable = status.kind === 'online' && status.health.vlm_enabled
  const maxMb = status.kind === 'online' ? status.health.limits?.max_upload_mb ?? 20 : 20

  const onDrop = (event: DragEvent<HTMLElement>) => {
    event.preventDefault()
    setDragging(false)
    onSelect(event.dataTransfer.files[0])
  }

  return (
    <section className="panel upload-panel" aria-labelledby="upload-title">
      <div className="panel-heading">
        <h2 id="upload-title">Image</h2>
        <span className="hint">PNG, JPEG or WebP · up to {maxMb} MB</span>
      </div>

      <input
        ref={input}
        type="file"
        accept="image/png,image/jpeg,image/webp"
        className="visually-hidden"
        tabIndex={-1}
        aria-hidden="true"
        data-testid="file-input"
        onChange={event => { onSelect(event.target.files?.[0]); event.target.value = '' }}
      />

      <div
        className={`dropzone ${dragging ? 'is-dragging' : ''} ${file ? 'has-file' : ''}`}
        onDragOver={event => { event.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        {file && preview ? (
          <div className="file-card">
            <img src={preview} alt="" className="file-thumb" />
            <div className="file-meta">
              <strong data-testid="file-name">{file.name}</strong>
              <span>{megabytes(file.size)}</span>
            </div>
            <button type="button" className="button button-ghost" onClick={() => input.current?.click()}>Replace</button>
          </div>
        ) : (
          <button type="button" className="dropzone-button" onClick={() => input.current?.click()}>
            <ImageUp size={26} aria-hidden="true" />
            <strong>Choose an image</strong>
            <span>or drop it here</span>
          </button>
        )}
      </div>

      {inputError && (
        <p className="notice notice-error" role="alert" data-testid="input-error">
          <TriangleAlert size={16} aria-hidden="true" /><span>{inputError}</span>
        </p>
      )}

      <label className={`switch-row ${vlmAvailable ? '' : 'is-disabled'}`}>
        <input
          type="checkbox"
          role="switch"
          checked={vlmAvailable && includeVlm}
          disabled={!vlmAvailable || running}
          onChange={event => onIncludeVlm(event.target.checked)}
          data-testid="vlm-toggle"
        />
        <span>
          <b>Experimental language observation</b>
          <small>{vlmAvailable
            ? 'Asks a vision-language model to describe the evidence crop. Often unreliable.'
            : 'Not available on this server: the language model needs a GPU. Predictions and evidence are unaffected.'}</small>
        </span>
      </label>

      <div className="actions">
        {file && !running && (
          <button type="button" className="button button-ghost" onClick={onClear}>
            <X size={16} aria-hidden="true" /> Clear
          </button>
        )}
        {running && (
          <button type="button" className="button button-ghost" onClick={onCancel} data-testid="cancel">
            <Square size={14} aria-hidden="true" /> Stop waiting
          </button>
        )}
        <button
          type="button"
          className="button button-primary"
          onClick={onAnalyse}
          disabled={!file || running}
          aria-busy={running}
          data-testid="analyse"
        >
          {running
            ? <><LoaderCircle className="spin" size={16} aria-hidden="true" /> Analysing…</>
            : <><ScanSearch size={16} aria-hidden="true" /> Analyse image</>}
        </button>
      </div>

      <StatusMessage state={state} elapsed={elapsed} />
    </section>
  )
}
