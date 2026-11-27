import { describe, expect, it } from "vitest"

import type { Job } from "~/lib/api/types"
import { upsertJob } from "./queries"

const job = (id: string, version: number, status: Job["status"] = "running"): Job => ({
  id,
  version,
  status,
  publication_id: null,
  type: "diagnostics.tick",
  progress: 0,
  message: "",
  error: null,
  result: null,
  attempts: 1,
  pause_requested: false,
  cancel_requested: false,
  created_at: "2026-11-27T00:00:00Z",
  updated_at: "2026-11-27T00:00:00Z",
  started_at: null,
  finished_at: null,
})

describe("upsertJob", () => {
  it("prepends unknown jobs", () => {
    expect(upsertJob([job("a", 1)], job("b", 1))?.map((j) => j.id)).toEqual(["b", "a"])
  })

  it("replaces with newer versions only", () => {
    const list = [job("a", 3)]
    expect(upsertJob(list, job("a", 2, "queued"))).toBe(list)
    expect(upsertJob(list, job("a", 4, "succeeded"))?.[0].status).toBe("succeeded")
  })

  it("leaves an unloaded cache alone", () => {
    expect(upsertJob(undefined, job("a", 1))).toBeUndefined()
  })
})
