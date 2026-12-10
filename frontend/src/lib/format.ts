export const pct = (value: number, digits = 1) => `${(value * 100).toFixed(digits)}%`

export const clamp = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value))

/** Width for a 0..1 score bar. */
export const barWidth = (value: number) => `${clamp(value, 0, 1) * 100}%`

export const shortCategory = (name: string) => name.replace(/ inconsistency$/i, '')

export const megabytes = (bytes: number) => `${(bytes / 1024 / 1024).toFixed(2)} MB`

export const plural = (count: number, one: string, many = `${one}s`) => `${count} ${count === 1 ? one : many}`

export function reportFileName(sourceName: string | undefined) {
  const stem = (sourceName ?? 'image').replace(/\.[^.]+$/, '').replace(/[^\w.-]+/g, '_').slice(0, 60) || 'image'
  return `tracelens-report-${stem}.txt`
}
