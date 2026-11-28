import { defineConfig } from 'vitest/config';

export default defineConfig({
  css: {
    preprocessorOptions: {
      scss: { api: 'modern-compiler' },
    },
  },
  test: {
    environment: 'happy-dom',
    include: ['*/src/**/*.test.ts'],
    reporters: ['default'],
  },
});
