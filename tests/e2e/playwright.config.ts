import { defineConfig, devices } from '@playwright/test'
import { WEB_URL } from './support/env'

// One worker: both specs change seeded rows in one database. The seed runs in global setup.
export default defineConfig({
  testDir: './specs',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 60_000,
  globalSetup: './global-setup.ts',
  reporter: [['html', { open: 'never', outputFolder: 'report' }], ['list']],
  use: {
    baseURL: WEB_URL,
    screenshot: 'on',
    trace: 'on',
    video: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } },
    },
  ],
})
