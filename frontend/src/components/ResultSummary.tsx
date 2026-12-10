import type { AnalysisResult } from '../api/types'
import { barWidth, pct, plural, shortCategory } from '../lib/format'

type Props = { result: AnalysisResult | null; roundTripMs: number | null }

function Meter({ value, threshold, label }: { value: number; threshold?: number; label: string }) {
  return (
    <div className="meter" role="img" aria-label={label}>
      <div className="meter-fill" style={{ width: barWidth(value) }} />
      {threshold !== undefined && <div className="meter-tick" style={{ left: barWidth(threshold) }} />}
    </div>
  )
}

export function ResultSummary({ result, roundTripMs }: Props) {
  if (!result) {
    return (
      <section className="panel summary-empty" aria-labelledby="summary-title">
        <h2 id="summary-title">Results</h2>
        <p>Choose an image and select <b>Analyse image</b>. You'll get a model prediction, the strongest
          artifact signal and any localised candidate regions, each labelled for what it is.</p>
      </section>
    )
  }
  const flagged = result.artifact_scores.filter(item => item.flagged).length
  const aiPredicted = result.ai_probability >= result.auth_threshold
  return (
    <section className="summary" aria-labelledby="summary-title" data-testid="summary">
      <h2 id="summary-title" className="visually-hidden">Results</h2>

      <article className={`panel stat stat-verdict ${aiPredicted ? 'is-ai' : 'is-authentic'}`}>
        <span className="stat-kicker">Model prediction</span>
        <p className="stat-value" data-testid="verdict">{result.verdict}</p>
        <p className="stat-caption" data-testid="score">AI-generated model score {pct(result.ai_probability)}</p>
        <Meter value={result.ai_probability} threshold={result.auth_threshold}
          label={`Score ${pct(result.ai_probability)} against decision threshold ${pct(result.auth_threshold)}`} />
        <p className="stat-foot">Decision threshold {pct(result.auth_threshold)} · Stage 1 classifier</p>
      </article>

      <article className="panel stat">
        <span className="stat-kicker">Strongest artifact signal</span>
        <p className="stat-value stat-value-sm" data-testid="top-category">{shortCategory(result.artifact_category)}</p>
        <p className="stat-caption">Artifact score {result.artifact_score.toFixed(3)}</p>
        <Meter value={result.artifact_score} label={`Artifact score ${result.artifact_score.toFixed(3)}`} />
        <p className="stat-foot">{result.artifact_flagged ? 'Above' : 'Below'} its category threshold · Stage 2 model</p>
      </article>

      <article className="panel stat">
        <span className="stat-kicker">Candidate evidence</span>
        <p className="stat-value" data-testid="regions">{plural(result.evidence_regions, 'region')}</p>
        <p className="stat-caption">{plural(flagged, 'category', 'categories')} above threshold</p>
        <p className="stat-foot">Candidate areas, not confirmed defects</p>
      </article>

      <p className="fine-print summary-meta" data-testid="timings">
        Server inference {result.inference_seconds?.toFixed(2) ?? '—'} s
        {roundTripMs !== null && <> · round trip {(roundTripMs / 1000).toFixed(2)} s</>}
        {result.processed_image_width && <> · analysed at {result.processed_image_width}×{result.processed_image_height} px</>}
        {' · '}Scores are model outputs, not calibrated probabilities that the image is AI-generated. A result below the threshold does not establish that an image is authentic.
      </p>
    </section>
  )
}
