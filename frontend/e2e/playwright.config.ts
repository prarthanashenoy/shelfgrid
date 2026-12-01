import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: '.',
  timeout: 40_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list']],
  use: {
    baseURL: process.env.SHELFGRID_URL ?? 'http://127.0.0.1:8080',
    headless: true,
    viewport: { width: 1440, height: 900 },
    actionTimeout: 10_000,
  },
  projects: [{ name: 'chromium' }],
});
