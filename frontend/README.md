# TraceLens frontend

React 19 + TypeScript (strict) + Vite 7. No UI framework; icons from `lucide-react`; system fonts only (no third-party requests).

```bash
npm ci
npm run dev      # Vite dev server; proxy /api to a running backend, or use the build below
npm run lint
npm run build    # type-check + production build into dist/, served by FastAPI at /
```

## Structure

| Path | Responsibility |
|---|---|
| `src/api/types.ts`, `src/api/client.ts` | API response types; `fetch` wrappers with typed errors (`busy`, `rate-limited`, `network`, …) |
| `src/hooks/useAnalysis.ts` | Request state machine: one request at a time, stale-response guard (request ids), "stop waiting", 120 s client timeout |
| `src/hooks/useServerStatus.ts` | Polls `/api/health` for readiness, device and VLM capability |
| `src/hooks/useZoomPan.ts` | Shared zoom/pan state (buttons, Ctrl/⌘ + wheel or pinch, drag, keyboard) |
| `src/hooks/useTheme.ts`, `useObjectUrl.ts` | Light/dark theme (saved locally); blob URLs for previews |
| `src/components/` | One component per page section |
| `src/lib/` | Formatting and status helpers |
| `src/styles/tokens.css` | All colours, spacing, type and motion tokens (light + dark) |
| `src/styles/base.css`, `components.css` | Reset/accessibility helpers; layout and components |

The app calls relative URLs (`api/analyze`, `api/health`), so it works behind any path prefix.
