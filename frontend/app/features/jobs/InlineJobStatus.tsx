import { Cancel01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Progress } from "~/components/ui/progress"
import type { Job } from "~/lib/api/types"
import { jobProgressText } from "./eta"
import { TERMINAL, useJobAction, useJobs, useJobTypes } from "./queries"

export function useJobLabel() {
  const { data: types } = useJobTypes()
  const map = new Map((types ?? []).map((item) => [item.type, item.description]))
  return (type: string) => map.get(type) ?? type
}

const DISMISSED_KEY = "book-studio:dismissed-job-errors"

/** Failed jobs the author closed; kept for the browser session so they stay closed. */
function useDismissedJobs() {
  const [ids, setIds] = useState<Set<string>>(() => {
    if (typeof window === "undefined") return new Set()
    try {
      return new Set(JSON.parse(sessionStorage.getItem(DISMISSED_KEY) ?? "[]") as string[])
    } catch {
      return new Set()
    }
  })
  const dismiss = (id: string) =>
    setIds((prev) => {
      const next = new Set(prev).add(id)
      sessionStorage.setItem(DISMISSED_KEY, JSON.stringify([...next].slice(-100)))
      return next
    })
  return { ids, dismiss }
}

export function formatJobError(error: string | null | undefined): string | null {
  if (!error) return null
  if (error.startsWith("sem handler para ")) {
    return "O worker não reconheceu esta tarefa. Reinicie o worker e tente novamente."
  }
  return error
}

/**
 * Displays active (or failed) jobs for a publication right inline inside a stage page,
 * so the author sees live progress without having to open the Activity drawer.
 */
export function InlineJobStatus({
  publicationId,
  types,
  excludeTypes,
  labels,
}: {
  publicationId: string
  types?: string[]
  excludeTypes?: string[]
  /** Per-Kind names for job types (e.g. "Âncora visual do mangá"); falls back to the API's. */
  labels?: Record<string, string>
}) {
  const { data: jobs } = useJobs(publicationId)
  const labelOf = useJobLabel()
  const dismissed = useDismissedJobs()
  const allowed = types ? new Set(types) : null
  const excluded = excludeTypes ? new Set(excludeTypes) : null

  const matches = (type: string) => {
    if (allowed && !allowed.has(type)) return false
    if (excluded?.has(type)) return false
    return true
  }

  const relevant = (jobs ?? []).filter((job) => matches(job.type) && !TERMINAL.has(job.status))

  // Only show a failure if the most recent job of these types failed (ignore older failures).
  const latestOfType =
    relevant.length === 0 ? (jobs ?? []).find((job) => matches(job.type)) : undefined
  const latestFailed =
    latestOfType?.status === "failed" && !dismissed.ids.has(latestOfType.id)
      ? latestOfType
      : undefined

  const list = latestFailed ? [latestFailed] : relevant
  if (list.length === 0) return null

  return (
    <div className="flex flex-col gap-2">
      {list.map((job) => (
        <InlineJobCard
          key={job.id}
          job={job}
          label={labels?.[job.type] || labelOf(job.type)}
          onDismiss={job.status === "failed" ? () => dismissed.dismiss(job.id) : undefined}
        />
      ))}
    </div>
  )
}

function InlineJobCard({
  job,
  label,
  onDismiss,
}: {
  job: Job
  label: string
  onDismiss?: () => void
}) {
  const { t } = useTranslation()
  const action = useJobAction()
  const run = (kind: "pause" | "resume" | "cancel") =>
    action.mutate({ id: job.id, action: kind }, { onError: (e) => toast.error(e.message) })

  const active = !TERMINAL.has(job.status)
  const pct = Math.round(job.progress * 100)
  const canPause = (job.status === "queued" || job.status === "running") && !job.pause_requested
  const canResume = job.status === "paused" || job.pause_requested
  const note = job.cancel_requested
    ? t("jobs.cancelling")
    : job.pause_requested
      ? t("jobs.pausing")
      : null

  return (
    <div
      role="status"
      aria-live="polite"
      className={
        job.status === "failed"
          ? "flex flex-col gap-2 rounded-lg border border-destructive/30 bg-destructive/5 p-4"
          : "flex flex-col gap-3 rounded-lg border border-mint-deep bg-mint-soft/70 p-4"
      }
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <span className="truncate font-medium text-sm text-ink">{label}</span>
          <Badge variant={job.status === "failed" ? "destructive" : "secondary"}>
            {t(`jobs.status.${job.status}`)}
          </Badge>
        </div>
        {onDismiss && (
          <Button
            size="icon-xs"
            variant="ghost"
            className="-my-1 text-destructive hover:bg-destructive/10 hover:text-destructive"
            aria-label={t("jobs.dismiss")}
            title={t("jobs.dismiss")}
            onClick={onDismiss}
          >
            <HugeiconsIcon icon={Cancel01Icon} size={14} strokeWidth={2} aria-hidden />
          </Button>
        )}
        {active && (
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-ink-soft tabular">{pct}%</span>
            {canPause && (
              <Button
                size="xs"
                variant="outline"
                disabled={action.isPending}
                onClick={() => run("pause")}
              >
                {t("jobs.pause")}
              </Button>
            )}
            {canResume && (
              <Button
                size="xs"
                variant="outline"
                disabled={action.isPending}
                onClick={() => run("resume")}
              >
                {t("jobs.resume")}
              </Button>
            )}
            {!job.cancel_requested && (
              <Button
                size="xs"
                variant="ghost"
                disabled={action.isPending}
                onClick={() => run("cancel")}
              >
                {t("jobs.cancel")}
              </Button>
            )}
          </div>
        )}
      </div>

      {active && <Progress value={pct} aria-label={label} />}

      {(job.error || note || job.message) && (
        <p
          className={job.status === "failed" ? "text-xs text-destructive" : "text-xs text-ink-soft"}
        >
          {formatJobError(job.error) ?? note ?? jobProgressText(job, t)}
        </p>
      )}
    </div>
  )
}
