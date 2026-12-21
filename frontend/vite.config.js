import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const { MEDIA_SERVICE_API_ORIGIN = 'http://127.0.0.1:8000' } = loadEnv(mode, process.cwd(), 'MEDIA_SERVICE_')
  const proxy = {
    '^/(auth|videos)(/|$)': { target: MEDIA_SERVICE_API_ORIGIN, changeOrigin: false },
  }

  return {
    plugins: [react()],
    server: { proxy },
    preview: { proxy },
  }
})
