import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect } from "react"

import { publicationKeys } from "~/features/library/queries"
import { API_BASE_URL, api, unwrap } from "~/lib/api/client"
import type { Job } from "~/lib/api/types"

const ALL = "all"

export const jobKeys = {
  root: ["jobs"] as const,
  list: (publicationId?: string) => ["jobs", publicationId ?? ALL] as const,
  types: ["jobs", "types"] as const,
}

export const TERMINAL: ReadonlySet<Job["status"]> = new Set(["succeeded", "failed", "cancelled"])

export function useJobs(publicationId?: string) {
  return useQuery({
    queryKey: jobKeys.list(publicationId),
    queryFn: () =>
      unwrap(
        api.GET("/api/jobs", {
          params: { query: publicationId ? { publication_id: publicationId } : {} },
        }),
      ),
  })
}

export function useJobTypes() {
  return useQuery({ queryKey: jobKeys.types, queryFn: () => unwrap(api.GET("/api/jobs/types")) })
}

export function upsertJob(list: Job[] | undefined, job: Job): Job[] | undefined {
  if (!list) return list
  const index = list.findIndex((j) => j.id === job.id)
  if (index === -1) return [job, ...list]
  if (list[index].version >= job.version) return list // stale event
  const next = list.slice()
  next[index] = job
  return next
}

/**
 * Subscribes to `/api/jobs/events` (SSE) and patches every cached job list.
 * When a job of a publication finishes, that publication's tree is refetched.
 */
export function useJobEvents(publicationId?: string) {
  const qc = useQueryClient()
  useEffect(() => {
    const url = new URL(`${API_BASE_URL}/api/jobs/events`)
    if (publicationId) url.searchParams.set("publication_id", publicationId)
    const source = new EventSource(url)
    const onJob = (event: MessageEvent<string>) => {
      const job = JSON.parse(event.data) as Job
      for (const [key] of qc.getQueriesData<Job[]>({ queryKey: jobKeys.root })) {
        const scope = key[1]
        if (scope === "types") continue
        if (scope !== ALL && scope !== job.publication_id) continue
        qc.setQueryData<Job[]>(key, (list) => upsertJob(list, job))
      }
      if (job.publication_id) {
        // Pages, sheets and the cover are saved as a job advances: refresh the studio view
        // on every event, and the whole publication when the job ends.
        void qc.invalidateQueries({
          queryKey: [...publicationKeys.detail(job.publication_id), "coloring"],
        })
        if (TERMINAL.has(job.status)) {
          void qc.invalidateQueries({ queryKey: publicationKeys.detail(job.publication_id) })
        }
      }
    }
    source.addEventListener("job", onJob)
    return () => {
      source.removeEventListener("job", onJob)
      source.close()
    }
  }, [qc, publicationId])
}

type Action = "pause" | "resume" | "cancel"

export function useJobAction() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, action }: { id: string; action: Action }) => {
      const params = { params: { path: { job_id: id } } }
      if (action === "pause") return unwrap(api.POST("/api/jobs/{job_id}/pause", params))
      if (action === "resume") return unwrap(api.POST("/api/jobs/{job_id}/resume", params))
      return unwrap(api.POST("/api/jobs/{job_id}/cancel", params))
    },
    onSuccess: (job) => {
      for (const [key] of qc.getQueriesData<Job[]>({ queryKey: jobKeys.root })) {
        if (key[1] !== "types") qc.setQueryData<Job[]>(key, (list) => upsertJob(list, job))
      }
    },
  })
}

export function useEnqueueJob() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (body: {
      type: string
      payload: Record<string, unknown>
      publication_id?: string
    }) => unwrap(api.POST("/api/jobs", { body })),
    onSuccess: () => void qc.invalidateQueries({ queryKey: jobKeys.root }),
  })
}
