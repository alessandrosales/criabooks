import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { api, unwrap } from "~/lib/api/client"
import type { PuzzleBook } from "~/lib/api/types"

export const puzzleKeys = {
  book: (id: string) => ["publications", id, "puzzles"] as const,
  preflight: (id: string) => ["publications", id, "puzzles", "preflight"] as const,
  geometry: (id: string) => ["publications", id, "puzzles", "geometry"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function usePuzzleBook(id: string) {
  return useQuery({
    queryKey: puzzleKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/puzzles/{publication_id}", pub(id))),
  })
}

export function usePuzzlePreflight(id: string) {
  return useQuery({
    queryKey: puzzleKeys.preflight(id),
    queryFn: () => unwrap(api.GET("/api/puzzles/{publication_id}/preflight", pub(id))),
  })
}

export function usePuzzleCoverGeometry(id: string) {
  return useQuery({
    queryKey: puzzleKeys.geometry(id),
    queryFn: () => unwrap(api.GET("/api/puzzles/{publication_id}/cover-geometry", pub(id))),
  })
}

export function useSetPuzzleCover(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title: string; prompt: string }) =>
      unwrap(api.PUT("/api/puzzles/{publication_id}/cover", { ...pub(id), body })),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export type PuzzleJob =
  | "outline"
  | "bible"
  | "concept"
  | "generate"
  | "page"
  | "page_edit"
  | "review"
  | "cover"
  | "export"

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
      kind:
        | "word_search"
        | "crossword"
        | "maze"
        | "dot_to_dot"
        | "sudoku"
        | "cryptogram"
        | "planner"
        | "papercraft"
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

export function useSetPuzzleBible(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (bible: Record<string, unknown> | null) =>
      unwrap(
        api.PUT("/api/puzzles/{publication_id}/bible", {
          ...pub(id),
          // biome-ignore lint/suspicious/noExplicitAny: the guide form edits a free-form document
          body: { bible: bible as any },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export type PuzzleOutlineDraft = {
  title: string
  theme: string
  words: string[]
}

/** Applies a full TipTap outline save against existing puzzle pages (patch, create, delete). */
export function useSavePuzzleOutline(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: async ({
      existing,
      next,
    }: {
      existing: PuzzleBook["pages"]
      next: PuzzleOutlineDraft[]
    }) => {
      const common = Math.min(existing.length, next.length)
      for (let i = 0; i < common; i++) {
        const prev = existing[i]
        const draft = next[i]
        const wordsChanged = JSON.stringify(prev.words) !== JSON.stringify(draft.words)
        if (prev.title !== draft.title || prev.theme !== draft.theme || wordsChanged) {
          await unwrap(
            api.PATCH("/api/puzzles/{publication_id}/pages/{page_id}", {
              params: { path: { publication_id: id, page_id: prev.id } },
              body: {
                title: draft.title,
                theme: draft.theme,
                words: draft.words,
                regenerate: false,
              },
            }),
          )
        }
      }
      for (let i = existing.length; i < next.length; i++) {
        const draft = next[i]
        const created = await unwrap(
          api.POST("/api/puzzles/{publication_id}/pages", {
            params: { path: { publication_id: id } },
            body: { title: draft.title, theme: draft.theme },
          }),
        )
        if (created.id && draft.words.length > 0) {
          await unwrap(
            api.PATCH("/api/puzzles/{publication_id}/pages/{page_id}", {
              params: { path: { publication_id: id, page_id: created.id } },
              body: { words: draft.words, regenerate: false },
            }),
          )
        }
      }
      for (let i = existing.length - 1; i >= next.length; i--) {
        await unwrap(
          api.DELETE("/api/puzzles/{publication_id}/pages/{page_id}", {
            params: { path: { publication_id: id, page_id: existing[i].id } },
          }),
        )
      }
    },
    onSuccess: () => void qc.invalidateQueries({ queryKey: puzzleKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}
