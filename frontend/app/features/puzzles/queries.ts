import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { api, unwrap } from "~/lib/api/client"

export const puzzleKeys = {
  book: (id: string) => ["publications", id, "puzzles"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function usePuzzleBook(id: string) {
  return useQuery({
    queryKey: puzzleKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/puzzles/{publication_id}", pub(id))),
  })
}

export type PuzzleJob = "outline" | "generate" | "page" | "export"

export function useStartPuzzleJob(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ job, payload = {} }: { job: PuzzleJob; payload?: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/puzzles/{publication_id}/jobs/{job}", {
          params: { path: { publication_id: id, job } },
          body: payload,
        }),
      ),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: jobKeys.list(id) })
      void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) })
    },
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useAddPuzzleSection(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: {
      kind: "word_search" | "crossword" | "maze" | "dot_to_dot" | "sudoku" | "cryptogram"
      title: string
    }) =>
      unwrap(
        api.POST("/api/puzzles/{publication_id}/sections", {
          params: { path: { publication_id: id } },
          body,
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useDeletePuzzleSection(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (sectionId: string) =>
      unwrap(
        api.DELETE("/api/puzzles/{publication_id}/sections/{section_id}", {
          params: { path: { publication_id: id, section_id: sectionId } },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useAddPuzzlePage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title?: string; theme?: string }) =>
      unwrap(
        api.POST("/api/puzzles/{publication_id}/pages", {
          params: { path: { publication_id: id } },
          body: { title: body.title ?? "", theme: body.theme ?? "" },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useUpdatePuzzlePage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({
      pageId,
      body,
    }: {
      pageId: string
      body: {
        title?: string
        theme?: string
        seed?: number
        words?: string[]
        clues?: Record<string, string>
        regenerate?: boolean
      }
    }) =>
      unwrap(
        api.PATCH("/api/puzzles/{publication_id}/pages/{page_id}", {
          params: { path: { publication_id: id, page_id: pageId } },
          body: { ...body, regenerate: body.regenerate ?? false },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useDeletePuzzlePage(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (pageId: string) =>
      unwrap(
        api.DELETE("/api/puzzles/{publication_id}/pages/{page_id}", {
          params: { path: { publication_id: id, page_id: pageId } },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}
