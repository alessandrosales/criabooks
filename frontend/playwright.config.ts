import { defineConfig, devices } from "@playwright/test"

// E2E runs its own API, worker and Vite on side ports with a throwaway database,
// so it never touches the dev data in backend/var/.
const API_PORT = 8100
const WEB_PORT = 5174
const DATA = "e2e/.data"
const backendEnv = {
  BOOK_STUDIO_DATABASE_URL: `sqlite:///${process.cwd()}/${DATA}/e2e.db`,
  BOOK_STUDIO_BLOB_ROOT: `${process.cwd()}/${DATA}/blobs`,
  BOOK_STUDIO_CORS_ORIGINS: `["http://127.0.0.1:${WEB_PORT}"]`,
  BOOK_STUDIO_SSE_POLL_SECONDS: "0.2",
}

export default defineConfig({
  testDir: "e2e",
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    locale: "pt-BR",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      // Start from an empty database. This must happen here, not in globalSetup:
      // Playwright starts web servers *before* globalSetup runs.
      command: `rm -rf ${DATA} && uv run --directory ../backend uvicorn book_studio.main:create_app --factory --port ${API_PORT}`,
      url: `http://127.0.0.1:${API_PORT}/health`,
      env: backendEnv,
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      // The worker has no port: wait for its start-up log line (it logs to stderr).
      command: "uv run --directory ../backend book-studio-worker",
      wait: { stderr: /worker \S+ started/ },
      env: backendEnv,
      timeout: 60_000,
    },
    {
      // Production build + preview: no dev-server dependency re-optimization mid-test.
      command: `npx react-router build && npx vite preview --port ${WEB_PORT} --strictPort --host 127.0.0.1`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      env: { VITE_API_BASE_URL: `http://127.0.0.1:${API_PORT}` },
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
})
