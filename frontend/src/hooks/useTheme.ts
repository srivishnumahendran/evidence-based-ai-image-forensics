import { useCallback, useEffect, useState } from 'react'

export type Theme = 'light' | 'dark'
const STORAGE_KEY = 'tracelens-theme'

function initialTheme(): Theme {
  // index.html sets data-theme before first paint (no flash); read it back here.
  const preset = document.documentElement.dataset.theme
  if (preset === 'light' || preset === 'dark') return preset
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

/** Follows the system setting until the visitor picks a theme; the choice is kept locally only. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#0e1116' : '#f7f7f5')
  }, [theme])

  useEffect(() => {
    const query = window.matchMedia('(prefers-color-scheme: dark)')
    const follow = (event: MediaQueryListEvent) => {
      let saved: string | null = null
      try { saved = localStorage.getItem(STORAGE_KEY) } catch { /* storage blocked */ }
      if (!saved) setTheme(event.matches ? 'dark' : 'light')
    }
    query.addEventListener('change', follow)
    return () => query.removeEventListener('change', follow)
  }, [])

  const toggle = useCallback(() => {
    setTheme(current => {
      const next = current === 'dark' ? 'light' : 'dark'
      try { localStorage.setItem(STORAGE_KEY, next) } catch { /* storage may be blocked */ }
      return next
    })
  }, [])

  return { theme, toggle }
}
