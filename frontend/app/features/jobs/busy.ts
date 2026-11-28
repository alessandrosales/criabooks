import { useTranslation } from "react-i18next"

import type { Job } from "~/lib/api/types"
import { focusProgressText, jobProgressText } from "./eta"
import { TERMINAL, useJobs } from "./queries"

/**
 * What an AI job is producing, in the worker's own vocabulary: "anchor", "bible", "cast",
 * "outline", "cover", "finishing", "character:<id>", "page:<id>", "chapter:<id>".
 */
export type BusyTarget = string

/** Single-step jobs whose target is known from the type alone (before any checkpoint). */
const TYPE_TARGET: Record<string, BusyTarget> = {
  anchor: "anchor",
  bible: "bible",
  script: "outline",
  outline: "outline",
  blueprint: "outline",
  cover: "cover",
  finishing: "finishing",
}

const PAYLOAD_TARGET: [key: string, prefix: string][] = [
  ["character_id", "character"],
  ["page_id", "page"],
  ["chapter_id", "chapter"],
]

function targetsOf(job: Job): BusyTarget[] {
  if (job.focus) return [job.focus]
  const payload = (job.payload ?? {}) as Record<string, unknown>
  const out: BusyTarget[] = []
  for (const [key, prefix] of PAYLOAD_TARGET) {
    const id = payload[key]
    if (typeof id === "string" && id) out.push(`${prefix}:${id}`)
  }
  const step = TYPE_TARGET[job.type.split(".")[1] ?? ""]
  if (step && out.length === 0) out.push(step)
  return out
}

export type AiBusy = {
  /** Whether an active job is producing ``target`` right now (or is queued for it). */
  isBusy: (target: BusyTarget) => boolean
  /** What the worker says about ``target`` (e.g. "Gerando character sheet: Nilo…"). */
  label: (target: BusyTarget) => string | undefined
  /** Any active AI job on the publication. */
  any: boolean
}

/** Live view of what the AI is generating for a publication, driven by the jobs feed. */
export function useAiBusy(publicationId: string | undefined): AiBusy {
  const { t } = useTranslation()
  const { data: jobs } = useJobs(publicationId)
  const map = new Map<BusyTarget, string>()
  const active = (jobs ?? []).filter((job) => !TERMINAL.has(job.status))
  for (const job of active) {
    const text = job.cancel_requested
      ? t("jobs.cancelling")
      : job.status === "queued"
        ? t("ai.queued")
        : job.status === "paused"
          ? t("ai.paused")
          : jobProgressText(job, t) || t("ai.generating")
    const focusText = job.cancel_requested ? null : focusProgressText(job, t)
    for (const target of targetsOf(job)) {
      if (!map.has(target)) map.set(target, job.focus === target && focusText ? focusText : text)
    }
  }
  return {
    isBusy: (target) => map.has(target),
    label: (target) => map.get(target),
    any: active.length > 0,
  }
}
