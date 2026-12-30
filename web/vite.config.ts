import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:17888',
      '/media': 'http://127.0.0.1:17888',
      '/games': 'http://127.0.0.1:17888',
      '/themes': 'http://127.0.0.1:17888',
      '/ws': { target: 'ws://127.0.0.1:17888', ws: true },
    },
  },
})
