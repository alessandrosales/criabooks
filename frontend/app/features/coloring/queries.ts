import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { toast } from "sonner"

import { jobKeys } from "~/features/jobs/queries"
import { API_BASE_URL, api, postForm, unwrap } from "~/lib/api/client"
import type { ColoringBook } from "~/lib/api/types"

/** Under the publication key, so a finished job (which invalidates it) refreshes the book. */
export const coloringKeys = {
  book: (id: string) => ["publications", id, "coloring"] as const,
  reading: (id: string) => ["publications", id, "coloring", "reading"] as const,
  lines: (id: string) => ["publications", id, "coloring", "lines"] as const,
  preflight: (id: string) => ["publications", id, "coloring", "preflight"] as const,
  geometry: (id: string) => ["publications", id, "coloring", "geometry"] as const,
  matter: (id: string) => ["publications", id, "coloring", "matter"] as const,
  presets: ["coloring", "presets"] as const,
}

const pub = (id: string) => ({ params: { path: { publication_id: id } } })

export function useColoringBook(id: string) {
  return useQuery({
    queryKey: coloringKeys.book(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}", pub(id))),
  })
}

export function useReading(id: string) {
  return useQuery({
    queryKey: coloringKeys.reading(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}/reading", pub(id))),
  })
}

export function useLines(id: string) {
  return useQuery({
    queryKey: coloringKeys.lines(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}/lines", pub(id))),
  })
}

export function usePreflight(id: string) {
  return useQuery({
    queryKey: coloringKeys.preflight(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}/preflight", pub(id))),
  })
}

/** Front/back pages (title, copyright, welcome, thanks, about) that the reader shows around the art. */
export function useMatterPages(id: string) {
  return useQuery({
    queryKey: coloringKeys.matter(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}/matter", pub(id))),
    refetchOnMount: "always",
  })
}

export function matterPageUrl(id: string, side: "front" | "back", index: number, version: string) {
  return `${API_BASE_URL}/api/coloring/${id}/matter/${side}/${index}?v=${version}`
}

export function useCoverGeometry(id: string) {
  return useQuery({
    queryKey: coloringKeys.geometry(id),
    queryFn: () => unwrap(api.GET("/api/coloring/{publication_id}/cover-geometry", pub(id))),
  })
}

/** Refetches the book (and its reports) after any edit. */
function useRefresh(id: string) {
  const qc = useQueryClient()
  return () => void qc.invalidateQueries({ queryKey: coloringKeys.book(id) })
}

function useBookMutation<TVars>(id: string, fn: (vars: TVars) => Promise<unknown>) {
  const refresh = useRefresh(id)
  return useMutation({
    mutationFn: fn,
    onSuccess: refresh,
    onError: (e: Error) => toast.error(e.message),
  })
}

export type ColoringJob =
  | "autopilot"
  | "bible"
  | "concept"
  | "blueprint"
  | "anchor"
  | "sheet"
  | "page"
  | "pages"
  | "page_edit"
  | "review"
  | "cover"
  | "finishing"
  | "export"

export function useStartJob(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ job, payload = {} }: { job: ColoringJob; payload?: Record<string, unknown> }) =>
      unwrap(
        api.POST("/api/coloring/{publication_id}/jobs/{job}", {
          params: { path: { publication_id: id, job } },
          body: { payload },
        }),
      ),
    onSuccess: () => void qc.invalidateQueries({ queryKey: jobKeys.root }),
    onError: (e: Error) => toast.error(e.message),
  })
}

export function usePatchPage(id: string) {
  return useBookMutation(
    id,
    ({
      pageId,
      ...body
    }: {
      pageId: string
      title?: string
      prompt?: string
      caption_text?: string
      character_ids?: string[]
    }) =>
      unwrap(
        api.PATCH("/api/coloring/{publication_id}/pages/{page_id}", {
          params: { path: { publication_id: id, page_id: pageId } },
          body,
        }),
      ),
  )
}

export function useSaveOutline(id: string) {
  return useBookMutation(
    id,
    (pages: { title: string; prompt: string; caption_text: string; character_ids?: string[] }[]) =>
      unwrap(
        api.PUT("/api/coloring/{publication_id}/outline", {
          ...pub(id),
          body: { pages },
        }),
      ),
  )
}

export function useAddPage(id: string) {
  return useBookMutation(id, (body: { prompt?: string; title?: string }) =>
    unwrap(
      api.POST("/api/coloring/{publication_id}/pages", {
        ...pub(id),
        body: { prompt: body.prompt ?? "", title: body.title ?? "" },
      }),
    ),
  )
}

export function useDeletePage(id: string) {
  return useBookMutation(id, (pageId: string) =>
    unwrap(
      api.DELETE("/api/coloring/{publication_id}/pages/{page_id}", {
        params: { path: { publication_id: id, page_id: pageId } },
      }),
    ),
  )
}

export function usePageFix(id: string) {
  return useBookMutation(
    id,
    ({ pageId, fix }: { pageId: string; fix: "thicken" | "reprocess" }) => {
      const params = { params: { path: { publication_id: id, page_id: pageId } } }
      return fix === "thicken"
        ? unwrap(api.POST("/api/coloring/{publication_id}/pages/{page_id}/thicken", params))
        : unwrap(api.POST("/api/coloring/{publication_id}/pages/{page_id}/reprocess", params))
    },
  )
}

export function useAddCharacter(id: string) {
  return useBookMutation(id, (body: { name: string; description: string }) =>
    unwrap(api.POST("/api/coloring/{publication_id}/characters", { ...pub(id), body })),
  )
}

export function usePatchCharacter(id: string) {
  return useBookMutation(
    id,
    ({ characterId, ...body }: { characterId: string; name?: string; description?: string }) =>
      unwrap(
        api.PATCH("/api/coloring/{publication_id}/characters/{character_id}", {
          params: { path: { publication_id: id, character_id: characterId } },
          body,
        }),
      ),
  )
}

export function useDeleteCharacter(id: string) {
  return useBookMutation(id, (characterId: string) =>
    unwrap(
      api.DELETE("/api/coloring/{publication_id}/characters/{character_id}", {
        params: { path: { publication_id: id, character_id: characterId } },
      }),
    ),
  )
}

export function useUploadCharacterReference(id: string) {
  return useBookMutation(id, ({ characterId, file }: { characterId: string; file: File }) => {
    const form = new FormData()
    form.append("image", file)
    return postForm(`/api/coloring/${id}/characters/${characterId}/reference`, form)
  })
}

export function useSetBible(id: string) {
  return useBookMutation(id, (bible: Record<string, unknown> | null) =>
    unwrap(api.PUT("/api/coloring/{publication_id}/bible", { ...pub(id), body: { bible } })),
  )
}

export function useAnchorActions(id: string) {
  return useBookMutation(
    id,
    (
      action: { kind: "upload"; file: File } | { kind: "page"; pageId: string } | { kind: "clear" },
    ) => {
      if (action.kind === "upload") {
        const form = new FormData()
        form.append("image", action.file)
        return postForm<ColoringBook>(`/api/coloring/${id}/anchor`, form)
      }
      if (action.kind === "page") {
        return unwrap(
          api.POST("/api/coloring/{publication_id}/anchor/from-page/{page_id}", {
            params: { path: { publication_id: id, page_id: action.pageId } },
          }),
        )
      }
      return unwrap(api.DELETE("/api/coloring/{publication_id}/anchor", pub(id)))
    },
  )
}

export function useSetCover(id: string) {
  return useBookMutation(id, (body: { title: string; prompt: string }) =>
    unwrap(api.PUT("/api/coloring/{publication_id}/cover", { ...pub(id), body })),
  )
}

export function useAnchorReferences(id: string) {
  return useBookMutation(
    id,
    (
      action:
        | { kind: "set"; presets: string[]; uploads: string[] }
        | { kind: "add"; files: File[] },
    ) => {
      if (action.kind === "add") {
        const form = new FormData()
        for (const file of action.files) form.append("images", file)
        return postForm<ColoringBook>(`/api/coloring/${id}/anchor/references`, form)
      }
      return unwrap(
        api.PUT("/api/coloring/{publication_id}/anchor/references", {
          ...pub(id),
          body: { presets: action.presets, uploads: action.uploads },
        }),
      )
    },
  )
}

export function layoutPresetUrl(key: string): string {
  return `${API_BASE_URL}/api/coloring/layout-presets/${key.split("/").map(encodeURIComponent).join("/")}`
}
