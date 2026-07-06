import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    // encaminha /api para o backend FastAPI durante o desenvolvimento
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
