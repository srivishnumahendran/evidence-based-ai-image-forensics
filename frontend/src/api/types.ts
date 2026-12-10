// Shapes returned by the TraceLens API (server/routes.py, server/presentation.py).

export type ArtifactScore = {
  name: string
  score: number
  threshold: number
  flagged: boolean
}

export type AnalysisResult = {
  verdict: string
  ai_probability: number
  auth_threshold: number
  artifact_category: string
  artifact_score: number
  artifact_flagged: boolean
  evidence_regions: number
  artifact_scores: ArtifactScore[]
  evidence_image: string
  evidence_probability_map: string
  evidence_boundaries: string
  evidence_peak_probability: number
  localization_threshold: number
  evidence_crop: string | null
  report: string
  vlm_observation: string | null
  vlm_invoked: boolean
  vlm_error?: string | null
  inference_seconds?: number
  processed_image_width?: number
  processed_image_height?: number
}

export type ReadinessState = 'not_started' | 'warming_up' | 'ready' | 'failed'

export type ServerHealth = {
  status: string
  app?: string
  version?: string
  device?: string
  vlm_enabled: boolean
  readiness: ReadinessState
  limits?: {
    max_upload_mb: number
    max_image_megapixels: number
    max_pending_analyses: number
    rate_limit_per_minute: number
  }
}

export const CATEGORY_NAMES = [
  'Edge / shape inconsistency',
  'Texture inconsistency',
  'Colour inconsistency',
  'Symbol / text inconsistency',
  'Semantic inconsistency',
  'Commonsense violation',
  'Physics violation',
] as const

export const ACCEPTED_TYPES = ['image/png', 'image/jpeg', 'image/webp']
export const MAX_UPLOAD_BYTES = 20 * 1024 * 1024
