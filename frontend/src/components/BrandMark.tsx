/** TraceLens mark: a lens with a signal trace running through it. Original vector artwork. */
export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg className="brand-mark" width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect width="32" height="32" rx="8" fill="var(--accent)" />
      <circle cx="14" cy="14" r="7.5" fill="none" stroke="var(--on-accent)" strokeWidth="2.25" />
      <path d="M4.5 15.5h4.25l2.5-4.5 3 6.5 2.25-3.5h3" fill="none" stroke="var(--on-accent)" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M19.6 19.6 25.5 25.5" stroke="var(--on-accent)" strokeWidth="2.75" strokeLinecap="round" />
    </svg>
  )
}
