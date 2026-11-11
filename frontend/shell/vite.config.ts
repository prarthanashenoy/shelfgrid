import { defineConfig } from 'vite';

export default defineConfig({
  css: {
    preprocessorOptions: {
      scss: { api: 'modern-compiler' },
    },
  },
  build: {
    outDir: '../dist',
    emptyOutDir: true,
    target: 'es2022',
  },
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8001',
      '/api/tracker': 'http://127.0.0.1:8002',
      '/api/insights': 'http://127.0.0.1:8003',
      '/mfe-catalog': 'http://127.0.0.1:5174',
      '/mfe-tracker': 'http://127.0.0.1:5175',
      '/mfe-insights': 'http://127.0.0.1:5176',
    },
  },
});
