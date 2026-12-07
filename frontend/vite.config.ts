import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // Relative asset paths: the build works at / and behind any reverse-proxy sub-path.
  base: './',
  // `npm run dev`: send API calls to a backend running locally (Docker or uvicorn) on :8502.
  server: { proxy: { '/api': 'http://127.0.0.1:8502' } },
})
