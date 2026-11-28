import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { api, unwrap } from "~/lib/api/client"
import type { ProseBook } from "~/lib/api/types"

export const proseKeys = {
  book: (id: string) => ["publications", id, "prose"] as const,
  preflight: (id: string) => ["publications", id, "prose", "preflight"] as const,
  geometry: (id: string) => ["publications", id, "prose", "geometry"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function useProseBook(id: string) {
  return useQuery({
    queryKey: proseKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/prose/{publication_id}", pub(id))),
  })
}

export function useProsePreflight(id: string) {
  return useQuery({
    queryKey: proseKeys.preflight(id),
    queryFn: () => unwrap(api.GET("/api/prose/{publication_id}/preflight", pub(id))),
  })
}

export function useProseCoverGeometry(id: string) {
  return useQuery({
    queryKey: proseKeys.geometry(id),
    queryFn: () => unwrap(api.GET("/api/prose/{publication_id}/cover-geometry", pub(id))),
  })
}

export function useSetProseCover(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title: string; prompt: string }) =>
      unwrap(api.PUT("/api/prose/{publication_id}/cover", { ...pub(id), body })),
    onSuccess: () => void qc.invalidateQueries({ queryKey: proseKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export type ProseJob =
  | "outline"
  | "bible"
  | "concept"
  | "chapter"
  | "chapter_edit"
  | "review"
  | "cover"
  | "export"

export function useStartProseJob(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ job, payload = {} }: { job: ProseJob; payload?: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/prose/{publication_id}/jobs/{job}", {
          params: { path: { publication_id: id, job } },
          body: payload,
        }),
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: jobKeys.list(id) })
      void qc.invalidateQueries({ queryKey: proseKeys.book(id) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useAddProseChapter(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title?: string; summary?: string }) =>
      unwrap(
        api.POST("/api/prose/{publication_id}/chapters", {
          params: { path: { publication_id: id } },
          body: { title: body.title ?? "", summary: body.summary ?? "" },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: proseKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useUpdateProseChapter(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({
      chapterId,
      body,
    }: {
      chapterId: string
      body: { title?: string; summary?: string; body?: string }
    }) =>
      unwrap(
        api.PATCH("/api/prose/{publication_id}/chapters/{chapter_id}", {
          params: { path: { publication_id: id, chapter_id: chapterId } },
          body,
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: proseKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useDeleteProseChapter(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (chapterId: string) =>
      unwrap(
        api.DELETE("/api/prose/{publication_id}/chapters/{chapter_id}", {
          params: { path: { publication_id: id, chapter_id: chapterId } },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: proseKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

function useProseMutation<V>(id: string, fn: (vars: V) => Promise<unknown>) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: () => void qc.invalidateQueries({ queryKey: proseKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useSetProseBible(id: string) {
  return useProseMutation(id, (bible: Record<string, unknown> | null) =>
    unwrap(
      api.PUT("/api/prose/{publication_id}/bible", {
        ...pub(id),
        // biome-ignore lint/suspicious/noExplicitAny: the guide form edits a free-form document
        body: { bible: bible as any },
      }),
    ),
  )
}

export function useProseCast(id: string) {
  return useProseMutation(
    id,
    (
      action:
        | { kind: "add"; name: string; description: string }
        | { kind: "patch"; characterId: string; description: string }
        | { kind: "delete"; characterId: string },
    ) => {
      if (action.kind === "add") {
        return unwrap(
          api.POST("/api/prose/{publication_id}/characters", {
            ...pub(id),
            body: { name: action.name, description: action.description },
          }),
        )
      }
      const path = { publication_id: id, character_id: action.characterId }
      if (action.kind === "patch") {
        return unwrap(
          api.PATCH("/api/prose/{publication_id}/characters/{character_id}", {
            params: { path },
            body: { description: action.description },
          }),
        )
      }
      return unwrap(
        api.DELETE("/api/prose/{publication_id}/characters/{character_id}", { params: { path } }),
      )
    },
  )
}

export type ProseOutlineDraft = {
  title: string
  summary: string
}

/** Applies a full TipTap outline save against existing prose chapters (patch, create, delete). */
export function useSaveProseOutline(id: string) {
  return useProseMutation(
    id,
    async ({ existing, next }: { existing: ProseBook["chapters"]; next: ProseOutlineDraft[] }) => {
      const common = Math.min(existing.length, next.length)
      for (let i = 0; i < common; i++) {
        const prev = existing[i]
        const draft = next[i]
        if (prev.title !== draft.title || prev.summary !== draft.summary) {
          await unwrap(
            api.PATCH("/api/prose/{publication_id}/chapters/{chapter_id}", {
              params: { path: { publication_id: id, chapter_id: prev.id } },
              body: { title: draft.title, summary: draft.summary },
            }),
          )
        }
      }
      for (let i = existing.length; i < next.length; i++) {
        const draft = next[i]
        await unwrap(
          api.POST("/api/prose/{publication_id}/chapters", {
            params: { path: { publication_id: id } },
            body: { title: draft.title, summary: draft.summary },
          }),
        )
      }
      for (let i = existing.length - 1; i >= next.length; i--) {
        await unwrap(
          api.DELETE("/api/prose/{publication_id}/chapters/{chapter_id}", {
            params: { path: { publication_id: id, chapter_id: existing[i].id } },
          }),
        )
      }
    },
  )
}
