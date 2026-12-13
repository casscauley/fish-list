import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  // Relative base so one build works at casscauley.github.io/whitewing/, a custom domain, or inside someone else's iframe.
  base: './',
  plugins: [vue(), tailwindcss()],
  server: { host: '0.0.0.0', port: 5193 },
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
})
