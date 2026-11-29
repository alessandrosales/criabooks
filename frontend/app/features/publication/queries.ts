import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { publicationKeys } from "~/features/library/queries"
import { api, unwrap } from "~/lib/api/client"
import type { Publication, PublicationTree } from "~/lib/api/types"

export function usePublication(id: string) {
  return useQuery({
    queryKey: publicationKeys.detail(id),
    queryFn: () =>
      unwrap(
        api.GET("/api/publications/{publication_id}", { params: { path: { publication_id: id } } }),
      ),
  })
}

/** Writes a PublicationOut into the cached tree (keeps sections) and refreshes the library. */
function useMergePublication(id: string) {
  const qc = useQueryClient()
  return (pub: Publication) => {
    qc.setQueryData<PublicationTree>(publicationKeys.detail(id), (tree) =>
      tree ? { ...tree, ...pub } : tree,
    )
    void qc.invalidateQueries({ queryKey: publicationKeys.all, exact: true })
  }
}

const path = (id: string) => ({ params: { path: { publication_id: id } } })

export function useSetBriefing(id: string) {
  const merge = useMergePublication(id)
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      unwrap(
        api.PUT("/api/publications/{publication_id}/briefing", { ...path(id), body: { data } }),
      ),
    onSuccess: merge,
  })
}

export function useSuggestBriefing(id: string) {
  return useMutation({
    mutationFn: ({ field, current }: { field: string | null; current: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/publications/{publication_id}/briefing/suggest", {
          ...path(id),
          body: { field, current },
        }),
      ),
  })
}

export function useSuggestSettings(id: string) {
  return useMutation({
    mutationFn: ({ field, current }: { field: string | null; current: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/publications/{publication_id}/settings/suggest", {
          ...path(id),
          body: { field, current },
        }),
      ),
  })
}

export function useTranslateTexts(id: string) {
  return useMutation({
    mutationFn: (texts: Record<string, string>) =>
      unwrap(
        api.POST("/api/publications/{publication_id}/translate", { ...path(id), body: { texts } }),
      ).then((res) => res.translations),
  })
}

export function useSetSettings(id: string) {
  const merge = useMergePublication(id)
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      unwrap(
        api.PUT("/api/publications/{publication_id}/settings", { ...path(id), body: { data } }),
      ),
    onSuccess: merge,
  })
}

export function useSetStage(id: string) {
  const merge = useMergePublication(id)
  return useMutation({
    mutationFn: (stage: string) =>
      unwrap(api.PUT("/api/publications/{publication_id}/stage", { ...path(id), body: { stage } })),
    onSuccess: merge,
  })
}

export function useRenamePublication(id: string) {
  const merge = useMergePublication(id)
  return useMutation({
    mutationFn: (title: string) =>
      unwrap(api.PATCH("/api/publications/{publication_id}", { ...path(id), body: { title } })),
    onSuccess: merge,
  })
}

export function useChangeKind(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (kind: string) =>
      unwrap(api.PUT("/api/publications/{publication_id}/kind", { ...path(id), body: { kind } })),
    onSuccess: (tree) => {
      qc.setQueryData(publicationKeys.detail(id), tree)
      void qc.invalidateQueries({ queryKey: publicationKeys.all })
    },
  })
}
