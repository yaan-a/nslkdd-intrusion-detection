import { defineConfig } from '@playwright/test';

// Tests run against the stack started by "docker compose up -d --build".
export default defineConfig({
  testDir: 'tests',
  forbidOnly: !!process.env['CI'],
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: process.env['FRONTEND_URL'] ?? 'http://localhost:4200',
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
});
