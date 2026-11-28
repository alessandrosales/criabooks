import {
  Alert02Icon,
  Cancel01Icon,
  Clock01Icon,
  Loading03Icon,
  PauseIcon,
  Tick02Icon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Button } from "~/components/ui/button"
import { Progress } from "~/components/ui/progress"
import type { Job } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { jobProgressText } from "./eta"
import { formatJobError, useJobLabel } from "./InlineJobStatus"
import { TERMINAL, useJobAction, useJobEvents, useJobs } from "./queries"

const LIMIT = 20

type Group = "active" | "failed" | "recent"

function groupOf(job: Job): Group {
  if (!TERMINAL.has(job.status)) return "active"
  return job.status === "failed" ? "failed" : "recent"
}

/** Counts of the publication's jobs, for the drawer's header line. */
export function useJobsSummary(publicationId?: string) {
  const { t } = useTranslation()
  const { data: jobs } = useJobs(publicationId)
  const list = jobs ?? []
  const active = list.filter((j) => groupOf(j) === "active").length
  const failed = list.filter((j) => groupOf(j) === "failed").length
  const parts = [
    active ? t("jobs.summary.active", { count: active }) : null,
    failed ? t("jobs.summary.failed", { count: failed }) : null,
  ].filter(Boolean)
  return parts.length ? parts.join(" · ") : t("jobs.summary.idle")
}

/** The job list grouped by what needs the author: running, failed, then recent history. */
export function JobsPanel({
  publicationId,
  showTitle = true,
}: {
  publicationId?: string
  showTitle?: boolean
}) {
  const { t } = useTranslation()
  const { data: jobs, isPending } = useJobs(publicationId)
  useJobEvents(publicationId)

  const list = (jobs ?? []).slice(0, LIMIT)
  const groups: { key: Group; items: Job[] }[] = (["active", "failed", "recent"] as const)
    .map((key) => ({ key, items: list.filter((j) => groupOf(j) === key) }))
    .filter((g) => g.items.length > 0)

  return (
    <section aria-label={t("jobs.title")} className="flex flex-col gap-6">
      {showTitle && (
        <h2 className="font-semibold text-muted-foreground text-xs uppercase tracking-widest">
          {t("jobs.title")}
        </h2>
      )}
      {isPending ? (
        <p className="text-muted-foreground text-sm">{t("common.loading")}</p>
      ) : groups.length === 0 ? (
        <div className="flex flex-col items-center gap-2 border border-dashed px-6 py-10 text-center">
          <HugeiconsIcon
            icon={Clock01Icon}
            size={20}
            strokeWidth={1.8}
            className="text-muted-foreground"
            aria-hidden
          />
          <p className="text-muted-foreground text-sm">{t("jobs.empty")}</p>
        </div>
      ) : (
        groups.map((g) => (
          <div key={g.key} className="flex flex-col gap-2.5">
            <h3 className="flex items-center gap-2 font-medium text-ink-soft text-xs">
              {t(`jobs.groups.${g.key}`)}
              <span className="text-muted-foreground tabular">{g.items.length}</span>
            </h3>
            <ul className="flex flex-col gap-2">
              {g.items.map((job) => (
                <li key={job.id}>
                  <JobCard job={job} />
                </li>
              ))}
            </ul>
          </div>
        ))
      )}
    </section>
  )
}

const STATUS_ICON = {
  queued: Clock01Icon,
  running: Loading03Icon,
  paused: PauseIcon,
  succeeded: Tick02Icon,
  failed: Alert02Icon,
  cancelled: Cancel01Icon,
} as const

function StatusIcon({ status }: { status: Job["status"] }) {
  return (
    <span
      className={cn(
        "inline-flex size-8 shrink-0 items-center justify-center rounded-full",
        status === "failed" && "bg-destructive/10 text-destructive",
        status === "succeeded" && "bg-deep text-on-deep",
        (status === "running" || status === "queued") && "bg-mint-soft text-deep",
        (status === "paused" || status === "cancelled") && "bg-muted text-muted-foreground",
      )}
    >
      <HugeiconsIcon
        icon={STATUS_ICON[status]}
        size={15}
        strokeWidth={2}
        className={status === "running" ? "animate-spin" : undefined}
        aria-hidden
      />
    </span>
  )
}

function useRelativeTime() {
  const { i18n } = useTranslation()
  const fmt = new Intl.RelativeTimeFormat(i18n.language || "pt-BR", { numeric: "auto" })
  return (iso: string) => {
    const seconds = Math.round((new Date(iso).getTime() - Date.now()) / 1000)
    const abs = Math.abs(seconds)
    if (abs < 60) return fmt.format(seconds, "second")
    if (abs < 3600) return fmt.format(Math.round(seconds / 60), "minute")
    if (abs < 86400) return fmt.format(Math.round(seconds / 3600), "hour")
    return fmt.format(Math.round(seconds / 86400), "day")
  }
}

function JobCard({ job }: { job: Job }) {
  const { t } = useTranslation()
  const labelOf = useJobLabel()
  const ago = useRelativeTime()
  const action = useJobAction()
  const run = (kind: "pause" | "resume" | "cancel") =>
    action.mutate({ id: job.id, action: kind }, { onError: (e) => toast.error(e.message) })

  const active = !TERMINAL.has(job.status)
  const failed = job.status === "failed"
  const pct = Math.round(job.progress * 100)
  const canPause = (job.status === "queued" || job.status === "running") && !job.pause_requested
  const canResume = job.status === "paused" || job.pause_requested
  const note = job.cancel_requested
    ? t("jobs.cancelling")
    : job.pause_requested
      ? t("jobs.pausing")
      : null
  const label = labelOf(job.type)
  const detail = failed ? formatJobError(job.error) : (note ?? jobProgressText(job, t))

  return (
    <article
      className={cn(
        "flex flex-col gap-3 border bg-surface p-3.5",
        failed && "border-destructive/30",
        active && "border-mint-deep",
      )}
    >
      <div className="flex items-start gap-3">
        <StatusIcon status={job.status} />
        <div className="flex min-w-0 flex-1 flex-col gap-0.5">
          <h4 className="font-medium text-ink text-sm leading-snug">{label}</h4>
          <p className="text-muted-foreground text-xs">
            {t(`jobs.status.${job.status}`)}
            {active ? ` · ${pct}%` : ""} · {ago(job.finished_at ?? job.updated_at)}
          </p>
        </div>
      </div>

      {detail && (
        <p
          aria-live="polite"
          className={cn(
            "text-xs leading-relaxed",
            failed ? "bg-destructive/5 px-2.5 py-2 text-destructive" : "text-ink-soft",
          )}
        >
          {detail}
        </p>
      )}

      {active && (
        <div className="flex flex-col gap-2.5">
          <Progress value={pct} aria-label={label} />
          <div className="flex flex-wrap justify-end gap-2">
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
        </div>
      )}
    </article>
  )
}
