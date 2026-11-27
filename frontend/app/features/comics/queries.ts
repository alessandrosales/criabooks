import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { api, unwrap } from "~/lib/api/client"

export const comicKeys = {
  book: (id: string) => ["publications", id, "comics"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function useComicBook(id: string) {
  return useQuery({
    queryKey: comicKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/comics/{publication_id}", pub(id))),
  })
}

export type ComicJob = "script" | "anchor" | "sheet" | "page" | "pages" | "export"

export function useStartComicJob(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ job, payload = {} }: { job: ComicJob; payload?: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/comics/{publication_id}/jobs/{job}", {
          params: { path: { publication_id: id, job } },
          body: payload,
        }),
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: jobKeys.list(id) })
      void qc.invalidateQueries({ queryKey: comicKeys.book(id) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useAddComicCharacter(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { name: string; description?: string }) =>
      unwrap(
        api.POST("/api/comics/{publication_id}/characters", {
          params: { path: { publication_id: id } },
          body: { name: body.name, description: body.description ?? "" },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useDeleteComicCharacter(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (characterId: string) =>
      unwrap(
        api.DELETE("/api/comics/{publication_id}/characters/{character_id}", {
          params: { path: { publication_id: id, character_id: characterId } },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useAddComicPage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title?: string; layout?: string }) =>
      unwrap(
        api.POST("/api/comics/{publication_id}/pages", {
          params: { path: { publication_id: id } },
          body: { title: body.title ?? "", layout: body.layout ?? "dramatic_4" },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useUpdateComicPage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({
      pageId,
      body,
    }: {
      pageId: string
      body: {
        title?: string
        layout?: string
        panels?: Record<string, unknown>[]
        compose?: boolean
      }
    }) =>
      unwrap(
        api.PATCH("/api/comics/{publication_id}/pages/{page_id}", {
          params: { path: { publication_id: id, page_id: pageId } },
          body: { ...body, compose: body.compose ?? false },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useDeleteComicPage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (pageId: string) =>
      unwrap(
        api.DELETE("/api/comics/{publication_id}/pages/{page_id}", {
          params: { path: { publication_id: id, page_id: pageId } },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}
