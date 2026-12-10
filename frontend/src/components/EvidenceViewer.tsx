import { useEffect, useState } from 'react'
import type { CSSProperties, ReactNode } from 'react'
import { Columns2, ImageUp, RotateCcw, SplitSquareHorizontal, ZoomIn, ZoomOut } from 'lucide-react'
import type { AnalysisResult } from '../api/types'
import { MAX_ZOOM, MIN_ZOOM, useZoomPan } from '../hooks/useZoomPan'

type ViewKey = 'overlay' | 'probability' | 'boundaries' | 'crop'
const VIEWS: { key: ViewKey; label: string; title: string }[] = [
  { key: 'overlay', label: 'Overlay', title: 'Evidence overlay' },
  { key: 'probability', label: 'Score map', title: 'Stage 2 score map (14 × 14)' },
  { key: 'boundaries', label: 'Region outlines', title: 'Cells above the localisation threshold' },
  { key: 'crop', label: 'Unaltered crop', title: 'Unaltered evidence crop' },
]

type Props = { result: AnalysisResult | null; preview: string | null }
type ZoomPan = ReturnType<typeof useZoomPan>

function Frame({ label, zoom, children }: { label: string; zoom: ZoomPan; children: ReactNode }) {
  return (
    <div
      ref={zoom.wheelRef}
      className={`frame ${zoom.view.zoom > 1 ? 'is-zoomed' : ''} ${zoom.dragging ? 'is-dragging' : ''}`}
      tabIndex={0}
      role="group"
      aria-label={`${label}. Zoom ${Math.round(zoom.view.zoom * 100)}%. Plus and minus zoom, arrow keys pan, 0 resets.`}
      {...zoom.handlers}
    >
      <div className="frame-content" style={zoom.style}>{children}</div>
    </div>
  )
}

function imageFor(result: AnalysisResult, view: ViewKey) {
  if (view === 'crop') return result.evidence_crop
  if (view === 'probability') return result.evidence_probability_map
  if (view === 'boundaries') return result.evidence_boundaries
  return result.evidence_image
}

export function EvidenceViewer({ result, preview }: Props) {
  const [view, setView] = useState<ViewKey>('overlay')
  const [compare, setCompare] = useState(false)
  const [split, setSplit] = useState(50)
  const zoom = useZoomPan()
  const { reset } = zoom

  // A new result (or a new image) starts from the default, unzoomed overlay.
  useEffect(() => { setView('overlay'); setCompare(false); reset() }, [result, preview, reset])

  const views = VIEWS.filter(item => item.key !== 'crop' || result?.evidence_crop)
  const active = VIEWS.find(item => item.key === view)!
  const evidence = result ? imageFor(result, view) : null
  const canCompare = !!result && !!preview && view !== 'crop'

  return (
    <section className="panel evidence" id="evidence" aria-labelledby="evidence-title">
      <div className="panel-heading">
        <h2 id="evidence-title">Visual evidence</h2>
        <div className="toolbar" role="toolbar" aria-label="Zoom">
          <button type="button" className="icon-button" onClick={() => zoom.zoomBy(0.8)} disabled={!preview || zoom.view.zoom <= MIN_ZOOM} aria-label="Zoom out"><ZoomOut size={17} aria-hidden="true" /></button>
          <output className="zoom-level" aria-live="off" data-testid="zoom-level">{Math.round(zoom.view.zoom * 100)}%</output>
          <button type="button" className="icon-button" onClick={() => zoom.zoomBy(1.25)} disabled={!preview || zoom.view.zoom >= MAX_ZOOM} aria-label="Zoom in"><ZoomIn size={17} aria-hidden="true" /></button>
          <button type="button" className="icon-button" onClick={zoom.reset} disabled={zoom.view.zoom === 1} aria-label="Reset zoom"><RotateCcw size={16} aria-hidden="true" /></button>
          <span className="toolbar-sep" aria-hidden="true" />
          <div className="segmented" role="group" aria-label="Layout">
            <button type="button" aria-pressed={!compare} onClick={() => setCompare(false)}><Columns2 size={15} aria-hidden="true" /> Side by side</button>
            <button type="button" aria-pressed={compare} onClick={() => setCompare(true)} disabled={!canCompare} data-testid="compare"><SplitSquareHorizontal size={15} aria-hidden="true" /> Compare</button>
          </div>
        </div>
      </div>

      {result && (
        <div className="tabs" role="tablist" aria-label="Evidence view">
          {views.map(item => (
            <button key={item.key} type="button" role="tab" aria-selected={view === item.key}
              onClick={() => { setView(item.key); if (item.key === 'crop') setCompare(false) }}>{item.label}</button>
          ))}
        </div>
      )}

      {!preview ? (
        <div className="frame-empty"><ImageUp size={28} aria-hidden="true" /><span>Your image and its evidence views will appear here.</span></div>
      ) : compare && canCompare && evidence ? (
        <figure className="compare">
          <Frame label={`Comparison of original and ${active.title.toLowerCase()}`} zoom={zoom}>
            <img src={preview} alt="Original image" draggable={false} />
            <img src={evidence} alt={active.title} draggable={false} className="compare-top"
              style={{ clipPath: `inset(0 ${100 - split}% 0 0)` } as CSSProperties} />
            <div className="compare-line" style={{ left: `${split}%` }} aria-hidden="true" />
          </Frame>
          <label className="compare-slider">
            <span className="visually-hidden">Comparison divider position</span>
            <input type="range" min={0} max={100} value={split} onChange={event => setSplit(Number(event.target.value))} data-testid="compare-slider" />
          </label>
          <figcaption className="compare-labels"><span>{active.title}</span><span>Original</span></figcaption>
        </figure>
      ) : (
        <div className="side-by-side">
          <figure>
            <figcaption>Original</figcaption>
            <Frame label="Original image" zoom={zoom}><img src={preview} alt="Original uploaded image" draggable={false} /></Frame>
          </figure>
          <figure>
            <figcaption>{result ? active.title : 'Model output'}</figcaption>
            {evidence ? (
              <Frame label={active.title} zoom={zoom}><img src={evidence} alt={active.title} draggable={false} data-testid="evidence-image" /></Frame>
            ) : (
              <div className="frame-empty"><span>Evidence views appear after analysis.</span></div>
            )}
          </figure>
        </div>
      )}

      {result && view === 'probability' && (
        <div className="scale-legend">
          <span>0</span><div className="scale-gradient" aria-hidden="true" /><span>1.0</span>
          <span className="fine-print">Fixed scale for every image · peak {result.evidence_peak_probability.toFixed(3)} · scores, not calibrated probabilities</span>
        </div>
      )}
      {result && view === 'boundaries' && (
        <p className="fine-print">Outlines mark grid cells (14 × 14) at or above the localisation threshold of {result.localization_threshold.toFixed(2)}. They are unverified candidate areas, not object boundaries.</p>
      )}
      {result && view === 'crop' && (
        <p className="fine-print">The crop is taken from the original pixels without colour changes. Enlarging it cannot restore lost detail.</p>
      )}
      <p className="fine-print">Highlighted areas are coarse 14 × 14 candidate regions from the separate Stage 2 model. They do not
        explain the Stage 1 detector's decision and may not correspond to a real visual defect.</p>
    </section>
  )
}
