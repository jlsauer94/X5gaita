import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  fullyParallel: false,
  retries: 0,
  reporter: 'list',
  use: { baseURL: 'http://127.0.0.1:5181', trace: 'retain-on-failure' },
  projects: [
    {
      name: 'desktop',
      use: { ...devices['Desktop Chrome'], channel: process.env.CI ? undefined : 'msedge' },
    },
    {
      name: 'mobile',
      use: {
        ...devices['Pixel 7'],
        browserName: 'chromium',
        channel: process.env.CI ? undefined : 'msedge',
      },
    },
  ],
  webServer: [
    {
      command: `${process.platform === 'win32' ? '..\\.venv\\Scripts\\python.exe' : '../.venv/bin/python'} ../scripts/serve_demo.py --port 8011`,
      url: 'http://127.0.0.1:8011/api/v1/health',
      env: {
        DATABASE_URL: 'sqlite:///./nqs-e2e.sqlite3',
        MIGRATION_DATABASE_URL: '',
        AUTH_ENABLED: 'false',
        APP_ENV: 'development',
        DEMO_MODE: 'true',
      },
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: 'npm run dev -- --port 5181 --bypass-lock',
      env: { NQS_API_TARGET: 'http://127.0.0.1:8011', NQS_E2E: 'true' },
      url: 'http://127.0.0.1:5181',
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})
