import type { Config } from "@react-router/dev/config"

export default {
  // Config options...
  // SPA mode: the API is the Python backend (ADR-0012)
  ssr: false,
} satisfies Config
