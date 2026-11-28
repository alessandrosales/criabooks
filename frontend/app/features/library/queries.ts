import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { api, unwrap } from "~/lib/api/client"

export const publicationKeys = {
  all: ["publications"] as const,
  detail: (id: string) => ["publications", id] as const,
}

export function usePublications() {
  return useQuery({
    queryKey: publicationKeys.all,
    queryFn: () => unwrap(api.GET("/api/publications")),
  })
}

export function useCreatePublication() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { kind: string; title: string; language: string }) =>
      unwrap(api.POST("/api/publications", { body })),
    onSuccess: (tree) => {
      qc.setQueryData(publicationKeys.detail(tree.id), tree)
      void qc.invalidateQueries({ queryKey: publicationKeys.all, exact: true })
    },
  })
}

export function useSuggestTitle() {
  return useMutation({
    mutationFn: (body: { kind: string; language: string; current_title?: string }) =>
      unwrap(
        api.POST("/api/publications/suggest-title", {
          body: {
            kind: body.kind,
            language: body.language,
            current_title: body.current_title ?? "",
          },
        }),
      ),
  })
}

export function useDeletePublication() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) =>
      unwrap(
        api.DELETE("/api/publications/{publication_id}", {
          params: { path: { publication_id: id } },
        }),
      ),
    onSuccess: (_data, id) => {
      qc.removeQueries({ queryKey: publicationKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: publicationKeys.all, exact: true })
    },
  })
}
