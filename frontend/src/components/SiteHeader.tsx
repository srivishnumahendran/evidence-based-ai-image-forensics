import { useEffect, useRef, useState } from 'react'
import { Menu, Moon, Sun, X } from 'lucide-react'
import { BrandMark } from './BrandMark'
import { ServerStatusBadge } from './ServerStatusBadge'
import type { ServerStatus } from '../hooks/useServerStatus'
import type { Theme } from '../hooks/useTheme'

const LINKS = [
  { href: '#analyse', label: 'Analyse' },
  { href: '#evidence', label: 'Evidence' },
  { href: '#report', label: 'Report' },
  { href: '#method', label: 'Method' },
]

type Props = { status: ServerStatus; theme: Theme; onToggleTheme: () => void }

export function SiteHeader({ status, theme, onToggleTheme }: Props) {
  const [open, setOpen] = useState(false)
  const toggleRef = useRef<HTMLButtonElement>(null)
  const navRef = useRef<HTMLElement>(null)

  // Escape or a click outside closes the mobile menu; focus returns to the menu button.
  useEffect(() => {
    if (!open) return
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { setOpen(false); toggleRef.current?.focus() }
    }
    const onPointer = (event: PointerEvent) => {
      const target = event.target as Node
      if (!navRef.current?.contains(target) && !toggleRef.current?.contains(target)) setOpen(false)
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('pointerdown', onPointer)
    return () => { document.removeEventListener('keydown', onKey); document.removeEventListener('pointerdown', onPointer) }
  }, [open])

  // Close if the viewport grows past the mobile breakpoint.
  useEffect(() => {
    const query = window.matchMedia('(min-width: 861px)')
    const onChange = () => { if (query.matches) setOpen(false) }
    query.addEventListener('change', onChange)
    return () => query.removeEventListener('change', onChange)
  }, [])

  const nextTheme = theme === 'dark' ? 'light' : 'dark'

  return (
    <header className="site-header">
      <div className="header-inner">
        <a className="brand" href="#top" aria-label="TraceLens home">
          <BrandMark />
          <span className="brand-name">TraceLens</span>
        </a>
        <nav id="site-nav" ref={navRef} className={`site-nav ${open ? 'is-open' : ''}`} aria-label="Sections">
          <ul>
            {LINKS.map(link => (
              <li key={link.href}><a href={link.href} onClick={() => setOpen(false)}>{link.label}</a></li>
            ))}
          </ul>
        </nav>
        <div className="header-tools">
          <ServerStatusBadge status={status} />
          <button type="button" className="icon-button" onClick={onToggleTheme} aria-label={`Switch to ${nextTheme} theme`} title={`Switch to ${nextTheme} theme`}>
            {theme === 'dark' ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
          </button>
          <button
            ref={toggleRef}
            type="button"
            className="icon-button menu-toggle"
            aria-expanded={open}
            aria-controls="site-nav"
            aria-label={open ? 'Close menu' : 'Open menu'}
            onClick={() => setOpen(value => !value)}
          >
            {open ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
          </button>
        </div>
      </div>
    </header>
  )
}
