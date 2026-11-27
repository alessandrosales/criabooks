import { defineConfig } from "vitest/config"

// Separate from vite.config.ts: the React Router plugin is not needed for unit tests.
export default defineConfig({
  resolve: { tsconfigPaths: true },
  test: {
    include: ["app/**/*.test.{ts,tsx}"],
    exclude: ["e2e/**", "node_modules/**"],
    environment: "node",
  },
})
