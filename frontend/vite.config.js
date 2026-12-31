import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // המדידה של עמוד הבית נבנית רק בענן. המניפסט אומר ל-tools/build_cloud.sh איך נקרא הקובץ.
  build: process.env.VITE_POSTHOG_KEY
    ? { manifest: true, rollupOptions: { input: ['index.html', 'src/home.js'] } }
    : {},
  server: {
    port: 5173,
    // ה-API חסום ב-CORS, לכן ה-dev server מפרוקסי /api אל ה-backend המקומי.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
