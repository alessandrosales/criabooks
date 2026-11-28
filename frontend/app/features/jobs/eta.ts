import type { TFunction } from "i18next"

import type { Job } from "~/lib/api/types"

/** Below this progress the extrapolation is too noisy to show. */
const MIN_PROGRESS = 0.02
const MIN_ELAPSED_MS = 20_000

function formatDuration(ms: number, t: TFunction): string {
  const minutes = Math.max(1, Math.round(ms / 60_000))
  if (minutes < 60) return t("jobs.duration.minutes", { count: minutes })
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  return rest === 0
    ? t("jobs.duration.hours", { count: hours })
    : t("jobs.duration.hoursMinutes", { hours, minutes: rest })
}

type PanelProgress = {
  page_done?: number
  page_total?: number
  page_eta?: number | null
  job_eta?: number | null
}

function detailOf(job: Job): PanelProgress | null {
  const d = job.progress_detail as PanelProgress | null | undefined
  return d && typeof d === "object" ? d : null
}

/** Remaining time of the whole job: the worker's per-panel estimate, else extrapolated. */
export function jobEta(job: Job, t: TFunction, now: number = Date.now()): string | null {
  if (job.status !== "running") return null
  const reported = detailOf(job)?.job_eta
  if (typeof reported === "number")
    return t("jobs.eta", { time: formatDuration(reported * 1000, t) })
  if (!job.started_at) return null
  if (job.progress < MIN_PROGRESS || job.progress >= 1) return null
  const elapsed = now - new Date(job.started_at).getTime()
  if (!Number.isFinite(elapsed) || elapsed < MIN_ELAPSED_MS) return null
  const remaining = (elapsed * (1 - job.progress)) / job.progress
  return t("jobs.eta", { time: formatDuration(remaining, t) })
}

/** "Compondo página 2 · quadro 3 de 4… · 45% · ~5 min restantes". */
export function jobProgressText(job: Job, t: TFunction): string {
  const parts = [job.message]
  if (job.progress > 0 && job.progress < 1) parts.push(`${Math.round(job.progress * 100)}%`)
  const eta = jobEta(job, t)
  if (eta) parts.push(eta)
  return parts.filter(Boolean).join(" · ")
}

/**
 * Short loader text for the item being drawn ("Carregando · 50% · ~3 min restantes"), based on
 * the panels already finished for that page. Null when the worker reports no panel detail.
 */
export function focusProgressText(job: Job, t: TFunction): string | null {
  const d = detailOf(job)
  if (!d || typeof d.page_done !== "number" || !d.page_total) return null
  const parts = [t("ai.loading"), `${Math.round((d.page_done / d.page_total) * 100)}%`]
  if (typeof d.page_eta === "number" && d.page_done < d.page_total) {
    parts.push(t("jobs.eta", { time: formatDuration(d.page_eta * 1000, t) }))
  }
  return parts.join(" · ")
}
