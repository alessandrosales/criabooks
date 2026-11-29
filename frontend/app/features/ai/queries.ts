import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { api, unwrap } from "~/lib/api/client"

export const aiKeys = {
  settings: ["ai"] as const,
  providers: ["providers"] as const,
  codex: ["providers", "codex"] as const,
}

/** Provider and model used by every book (a workspace setting, not a book setting). */
export function useAiSettings() {
  return useQuery({ queryKey: aiKeys.settings, queryFn: () => unwrap(api.GET("/api/ai")) })
}

export function useSaveAiSettings() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { provider: "" | "codex" | "openai" | "gemini"; model: string }) =>
      unwrap(api.PUT("/api/ai", { body })),
    onSuccess: (data) => qc.setQueryData(aiKeys.settings, data),
  })
}

export function useCodexStatus() {
  return useQuery({
    queryKey: aiKeys.codex,
    queryFn: () => unwrap(api.GET("/api/providers/codex")),
    // While the device-code login is pending, poll until the user authorizes.
    refetchInterval: (query) => (query.state.data?.pending ? 2000 : false),
  })
}

export function useCodexAction() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (kind: "login" | "logout") =>
      kind === "login"
        ? unwrap(api.POST("/api/providers/codex/login"))
        : unwrap(api.POST("/api/providers/codex/logout")),
    onSuccess: (data) => {
      qc.setQueryData(aiKeys.codex, data)
      void qc.invalidateQueries({ queryKey: aiKeys.providers })
      void qc.invalidateQueries({ queryKey: aiKeys.settings })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}
