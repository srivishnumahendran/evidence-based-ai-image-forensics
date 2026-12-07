import { Sparkles } from 'lucide-react'
import type { AnalysisResult } from '../api/types'
import type { ServerStatus } from '../hooks/useServerStatus'

type Props = { result: AnalysisResult | null; status: ServerStatus; requested: boolean }

function message({ result, status, requested }: Props) {
  const enabled = status.kind === 'online' && status.health.vlm_enabled
  if (result?.vlm_invoked) return result.vlm_observation || 'The language model did not return a usable observation.'
  if (result?.vlm_error) return result.vlm_error
  if (!enabled) return 'Not available on this deployment. The language model needs a GPU, and this server runs on CPU only. The prediction and evidence above do not depend on it.'
  if (result && requested) return 'Not run: no flagged category had localised candidate regions to describe.'
  return 'Off. Turn on "Experimental language observation" before analysing to request a description.'
}

export function VlmPanel(props: Props) {
  return (
    <section className="panel vlm" aria-labelledby="vlm-title">
      <div className="panel-heading">
        <h2 id="vlm-title"><Sparkles size={17} aria-hidden="true" /> Language observation</h2>
        <span className="tag">Experimental</span>
      </div>
      <p className="vlm-text" data-testid="vlm-text">{message(props)}</p>
      <p className="fine-print">When enabled, Qwen2.5-VL describes an unaltered crop chosen by the evidence model. It can be wrong and never changes the prediction.</p>
    </section>
  )
}
