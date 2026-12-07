import { useCallback, useEffect, useRef, useState } from 'react'
import type { KeyboardEvent, PointerEvent } from 'react'
import { clamp } from '../lib/format'

export const MIN_ZOOM = 1
export const MAX_ZOOM = 8

export type View = { zoom: number; x: number; y: number }
const RESET: View = { zoom: 1, x: 0, y: 0 }

/** Limit panning so the image cannot be dragged entirely out of its frame. */
function bound(view: View): View {
  const limit = (view.zoom - 1) / (2 * view.zoom) // fraction of the frame, in image units
  return { zoom: view.zoom, x: clamp(view.x, -limit, limit), y: clamp(view.y, -limit, limit) }
}

/**
 * Shared zoom/pan state. One instance can drive several panels so the original image and the
 * evidence view stay aligned. Offsets are fractions of the frame, so panels of any size agree.
 */
export function useZoomPan() {
  const [view, setView] = useState<View>(RESET)
  const [drag, setDrag] = useState<{ id: number; x: number; y: number; w: number; h: number } | null>(null)

  const zoomBy = useCallback((factor: number) => {
    setView(v => bound({ ...v, zoom: clamp(v.zoom * factor, MIN_ZOOM, MAX_ZOOM) }))
  }, [])
  const reset = useCallback(() => setView(RESET), [])
  const zoomRef = useRef(1)
  useEffect(() => { zoomRef.current = view.zoom }, [view.zoom])

  // React registers wheel listeners as passive, so zooming needs a native listener that may call
  // preventDefault. Plain scrolling over an unzoomed image still scrolls the page; pinch
  // (ctrl+wheel) or Cmd/Ctrl+scroll zooms.
  const wheelRef = useCallback((element: HTMLElement | null) => {
    if (!element) return
    const onWheel = (event: globalThis.WheelEvent) => {
      if (!event.ctrlKey && !event.metaKey && zoomRef.current === 1) return
      event.preventDefault()
      zoomBy(event.deltaY < 0 ? 1.15 : 1 / 1.15)
    }
    element.addEventListener('wheel', onWheel, { passive: false })
    return () => element.removeEventListener('wheel', onWheel)
  }, [zoomBy])
  const panBy = useCallback((dx: number, dy: number) => {
    setView(v => bound({ ...v, x: v.x + dx / v.zoom, y: v.y + dy / v.zoom }))
  }, [])

  const handlers = {
    onPointerDown: (event: PointerEvent<HTMLElement>) => {
      if (view.zoom === 1) return
      const rect = event.currentTarget.getBoundingClientRect()
      event.currentTarget.setPointerCapture(event.pointerId)
      setDrag({ id: event.pointerId, x: event.clientX, y: event.clientY, w: rect.width, h: rect.height })
    },
    onPointerMove: (event: PointerEvent<HTMLElement>) => {
      if (!drag || drag.id !== event.pointerId) return
      setView(v => bound({ ...v, x: v.x + (event.clientX - drag.x) / drag.w / v.zoom, y: v.y + (event.clientY - drag.y) / drag.h / v.zoom }))
      setDrag({ ...drag, x: event.clientX, y: event.clientY })
    },
    onPointerUp: () => setDrag(null),
    onPointerCancel: () => setDrag(null),
    onKeyDown: (event: KeyboardEvent<HTMLElement>) => {
      const step = 0.1
      const actions: Record<string, () => void> = {
        '+': () => zoomBy(1.25), '=': () => zoomBy(1.25), '-': () => zoomBy(0.8), '0': reset,
        ArrowLeft: () => panBy(step, 0), ArrowRight: () => panBy(-step, 0),
        ArrowUp: () => panBy(0, step), ArrowDown: () => panBy(0, -step),
      }
      const action = actions[event.key]
      if (!action || (event.key.startsWith('Arrow') && view.zoom === 1)) return
      event.preventDefault()
      action()
    },
  }

  const style = {
    transform: `scale(${view.zoom}) translate(${view.x * 100}%, ${view.y * 100}%)`,
  }

  return { view, zoomBy, reset, handlers, wheelRef, style, dragging: drag !== null }
}
