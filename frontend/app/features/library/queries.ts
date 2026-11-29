import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { API_BASE_URL, api, postForm, unwrap } from "~/lib/api/client"
import type { PublicationTree } from "~/lib/api/types"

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

/** Download link of the whole book as a `.zip` (structure, settings, identity and files). */
export function archiveUrl(publicationId: string): string {
  return `${API_BASE_URL}/api/publications/${encodeURIComponent(publicationId)}/archive`
}

export function useImportPublication() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData()
      form.append("file", file)
      return postForm<PublicationTree>("/api/publications/import", form)
    },
    onSuccess: (tree) => {
      qc.setQueryData(publicationKeys.detail(tree.id), tree)
      void qc.invalidateQueries({ queryKey: publicationKeys.all, exact: true })
    },
  })
}
