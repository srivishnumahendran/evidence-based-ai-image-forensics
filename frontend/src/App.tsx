import { useEffect, useState } from 'react'
import { ArtifactBreakdown } from './components/ArtifactBreakdown'
import { EvidenceViewer } from './components/EvidenceViewer'
import { MethodNotes } from './components/MethodNotes'
import { ReportPanel } from './components/ReportPanel'
import { ResultSummary } from './components/ResultSummary'
import { SiteFooter } from './components/SiteFooter'
import { SiteHeader } from './components/SiteHeader'
import { UploadPanel } from './components/UploadPanel'
import { VlmPanel } from './components/VlmPanel'
import { useAnalysis } from './hooks/useAnalysis'
import type { AnalysisState } from './hooks/useAnalysis'
import { useObjectUrl } from './hooks/useObjectUrl'
import { useServerStatus } from './hooks/useServerStatus'
import { useTheme } from './hooks/useTheme'
import { pct, plural } from './lib/format'

/** One sentence for screen readers whenever the analysis state changes. */
function announcement(state: AnalysisState): string {
  switch (state.phase) {
    case 'selected': return `${state.file.name} selected. Ready to analyse.`
    case 'running': return 'Analysis started.'
    case 'done': return `Analysis complete. Model prediction: ${state.result.verdict}, score ${pct(state.result.ai_probability)}. ${plural(state.result.evidence_regions, 'candidate region')}.`
    case 'stopped': return state.reason === 'timeout' ? 'Stopped waiting after the time limit.' : 'Stopped waiting for the result.'
    default: return ''
  }
}

export default function App() {
  const { theme, toggle } = useTheme()
  const analysis = useAnalysis()
  const { state } = analysis
  const [includeVlm, setIncludeVlm] = useState(false)
  // Re-check readiness after each completed analysis (a cold server becomes ready then).
  const status = useServerStatus(state.phase === 'done' ? state.result : null)
  const file = state.phase === 'empty' ? null : state.file
  const preview = useObjectUrl(file)
  const result = state.phase === 'done' ? state.result : null
  const version = status.kind === 'online' ? status.health.version : undefined
  const [announce, setAnnounce] = useState('')
  useEffect(() => { setAnnounce(announcement(state)) }, [state])

  return (
    <div className="app" id="top">
      <a className="skip-link" href="#analyse">Skip to analysis</a>
      <SiteHeader status={status} theme={theme} onToggleTheme={toggle} />

      <main className="main">
        <section className="intro" aria-labelledby="page-title">
          <h1 id="page-title">Look closer at how an image was made</h1>
          <p>TraceLens estimates whether an image is AI-generated and, from a separate model, shows candidate visual
            evidence you can inspect yourself. It is a research prototype: treat the output as a lead, not proof.</p>
        </section>

        <div className="workspace" id="analyse">
          <UploadPanel
            state={state}
            inputError={analysis.inputError}
            preview={preview}
            status={status}
            includeVlm={includeVlm}
            onIncludeVlm={setIncludeVlm}
            onSelect={analysis.selectFile}
            onAnalyse={() => analysis.start(includeVlm)}
            onCancel={analysis.cancel}
            onClear={analysis.clear}
          />
          <ResultSummary result={result} roundTripMs={state.phase === 'done' ? state.roundTripMs : null} />
        </div>

        <EvidenceViewer result={result} preview={preview} />

        <div className="two-col">
          <ArtifactBreakdown result={result} />
          <ReportPanel result={result} fileName={file?.name} appVersion={version} />
        </div>

        <VlmPanel result={result} status={status} requested={state.phase === 'done' && includeVlm} />
        <MethodNotes />
      </main>

      <SiteFooter version={version} />
      <div className="visually-hidden" role="status" aria-live="polite" data-testid="announcer">{announce}</div>
    </div>
  )
}
