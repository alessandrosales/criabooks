import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { API_BASE_URL, api, postForm, unwrap } from "~/lib/api/client"
import type { ComicBook } from "~/lib/api/types"

export function comicPresetUrl(key: string) {
  return `${API_BASE_URL}/api/comics/presets/${key.split("/").map(encodeURIComponent).join("/")}`
}

export const comicKeys = {
  book: (id: string) => ["publications", id, "comics"] as const,
  preflight: (id: string) => ["publications", id, "comics", "preflight"] as const,
  geometry: (id: string) => ["publications", id, "comics", "geometry"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function useComicBook(id: string) {
  return useQuery({
    queryKey: comicKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/comics/{publication_id}", pub(id))),
  })
}

export function useComicPreflight(id: string) {
  return useQuery({
    queryKey: comicKeys.preflight(id),
    queryFn: () => unwrap(api.GET("/api/comics/{publication_id}/preflight", pub(id))),
  })
}

export function useComicCoverGeometry(id: string) {
  return useQuery({
    queryKey: comicKeys.geometry(id),
    queryFn: () => unwrap(api.GET("/api/comics/{publication_id}/cover-geometry", pub(id))),
  })
}

export function useSetComicCover(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: { title: string; prompt: string }) =>
      unwrap(api.PUT("/api/comics/{publication_id}/cover", { ...pub(id), body })),
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export type ComicJob =
  | "script"
  | "bible"
  | "concept"
  | "anchor"
  | "sheet"
  | "page"
  | "pages"
  | "page_edit"
  | "review"
  | "cover"
  | "export"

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

function useComicMutation<V>(id: string, fn: (vars: V) => Promise<unknown>) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: () => void qc.invalidateQueries({ queryKey: comicKeys.book(id) }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function useSetComicBible(id: string) {
  return useComicMutation(id, (bible: Record<string, unknown> | null) =>
    unwrap(
      api.PUT("/api/comics/{publication_id}/bible", {
        ...pub(id),
        // biome-ignore lint/suspicious/noExplicitAny: the guide form edits a free-form document
        body: { bible: bible as any },
      }),
    ),
  )
}

export function usePatchComicCharacter(id: string) {
  return useComicMutation(id, (vars: { characterId: string; description: string }) =>
    unwrap(
      api.PATCH("/api/comics/{publication_id}/characters/{character_id}", {
        params: { path: { publication_id: id, character_id: vars.characterId } },
        body: { description: vars.description },
      }),
    ),
  )
}

export function useComicAnchor(id: string) {
  return useComicMutation(id, (action: { kind: "upload"; file: File } | { kind: "clear" }) => {
    if (action.kind === "upload") {
      const form = new FormData()
      form.append("image", action.file)
      return postForm<ComicBook>(`/api/comics/${id}/anchor`, form)
    }
    return unwrap(api.DELETE("/api/comics/{publication_id}/anchor", pub(id)))
  })
}

export function useComicAnchorReferences(id: string) {
  return useComicMutation(
    id,
    (
      action:
        | { kind: "set"; presets: string[]; uploads: string[] }
        | { kind: "add"; files: File[] },
    ) => {
      if (action.kind === "add") {
        const form = new FormData()
        for (const file of action.files) form.append("images", file)
        return postForm<ComicBook>(`/api/comics/${id}/anchor/references`, form)
      }
      return unwrap(
        api.PUT("/api/comics/{publication_id}/anchor/references", {
          ...pub(id),
          body: { presets: action.presets, uploads: action.uploads },
        }),
      )
    },
  )
}

export type ComicOutlineDraft = {
  title: string
  panels: Record<string, unknown>[]
}

/** Applies a full TipTap script save against existing comic pages (patch, create, delete). */
export function useSaveComicOutline(id: string) {
  return useComicMutation(
    id,
    async ({ existing, next }: { existing: ComicBook["pages"]; next: ComicOutlineDraft[] }) => {
      const common = Math.min(existing.length, next.length)
      for (let i = 0; i < common; i++) {
        const prev = existing[i]
        const draft = next[i]
        if (
          prev.title !== draft.title ||
          JSON.stringify(prev.panels) !== JSON.stringify(draft.panels)
        ) {
          await unwrap(
            api.PATCH("/api/comics/{publication_id}/pages/{page_id}", {
              params: { path: { publication_id: id, page_id: prev.id } },
              body: { title: draft.title, panels: draft.panels, compose: false },
            }),
          )
        }
      }
      for (let i = existing.length; i < next.length; i++) {
        const draft = next[i]
        const created = await unwrap(
          api.POST("/api/comics/{publication_id}/pages", {
            params: { path: { publication_id: id } },
            body: { title: draft.title, layout: "dramatic_4" },
          }),
        )
        if (created.id && draft.panels.length > 0) {
          await unwrap(
            api.PATCH("/api/comics/{publication_id}/pages/{page_id}", {
              params: { path: { publication_id: id, page_id: created.id } },
              body: { title: draft.title, panels: draft.panels, compose: false },
            }),
          )
        }
      }
      for (let i = existing.length - 1; i >= next.length; i--) {
        await unwrap(
          api.DELETE("/api/comics/{publication_id}/pages/{page_id}", {
            params: { path: { publication_id: id, page_id: existing[i].id } },
          }),
        )
      }
    },
  )
}
