import type { AnalysisResult } from '../api/types'
import { CATEGORY_NAMES } from '../api/types'
import { barWidth, shortCategory } from '../lib/format'

export function ArtifactBreakdown({ result }: { result: AnalysisResult | null }) {
  const rows = CATEGORY_NAMES.map(name =>
    result?.artifact_scores.find(item => item.name === name) ?? { name, score: 0, threshold: 1, flagged: false })

  return (
    <section className="panel" aria-labelledby="artifacts-title">
      <div className="panel-heading">
        <h2 id="artifacts-title">Artifact categories</h2>
        <span className="hint">Stage 2 · seven independent scores</span>
      </div>
      <p className="panel-intro">Each category has its own threshold (the tick), selected on a small validation set. Scores
        above it are marked. Texture and semantics were frequently flagged in the evaluated X-AIGD test split.</p>
      <ul className="artifact-list" data-testid="artifact-list">
        {rows.map(row => (
          <li key={row.name} className={row.flagged ? 'is-flagged' : ''}>
            <div className="artifact-label">
              <span>{shortCategory(row.name)}</span>
              <span className="artifact-score">
                {result ? row.score.toFixed(3) : '—'}
                {result && row.flagged && <span className="flag">above threshold</span>}
              </span>
            </div>
            <div className="meter" role="img" aria-label={result
              ? `${shortCategory(row.name)}: score ${row.score.toFixed(3)}, threshold ${row.threshold.toFixed(2)}${row.flagged ? ', above threshold' : ''}`
              : `${shortCategory(row.name)}: not analysed`}>
              <div className="meter-fill" style={{ width: barWidth(result ? row.score : 0) }} />
              {result && <div className="meter-tick" style={{ left: barWidth(row.threshold) }} />}
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
