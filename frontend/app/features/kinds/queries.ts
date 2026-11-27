import { useQuery } from "@tanstack/react-query"

import { api, unwrap } from "~/lib/api/client"
import type { Kind } from "~/lib/api/types"

export const kindKeys = {
  all: ["kinds"] as const,
  schemas: (key: string) => ["kinds", key, "schemas"] as const,
}

export function useKinds() {
  return useQuery({
    queryKey: kindKeys.all,
    queryFn: () => unwrap(api.GET("/api/kinds")),
    staleTime: Number.POSITIVE_INFINITY, // the registry only changes with a deploy
  })
}

export function useKindMap(): Record<string, Kind> {
  const { data } = useKinds()
  return Object.fromEntries((data ?? []).map((k) => [k.key, k]))
}

export function useKindSchemas(key: string | undefined) {
  return useQuery({
    queryKey: kindKeys.schemas(key ?? ""),
    queryFn: () =>
      unwrap(api.GET("/api/kinds/{key}/schemas", { params: { path: { key: key ?? "" } } })),
    enabled: Boolean(key),
    staleTime: Number.POSITIVE_INFINITY,
  })
}
