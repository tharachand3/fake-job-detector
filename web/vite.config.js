import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // Pass API calls on to FastAPI, so the browser sees one address.
    proxy: { '/api': 'http://127.0.0.1:8000' },
    // The page reads its accuracy numbers from ../reports/.
    fs: { allow: ['..'] },
  },
})
