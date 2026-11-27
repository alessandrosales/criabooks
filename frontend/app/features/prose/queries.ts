import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { api, unwrap } from "~/lib/api/client"

export const proseKeys = {
  book: (id: string) => ["publications", id, "prose"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function useProseBook(id: string) {
  return useQuery({
    queryKey: proseKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/prose/{publication_id}", pub(id))),
  })
}

export type ProseJob = "outline" | "chapter" | "export"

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
