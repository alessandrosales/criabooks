import { Loading03Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Progress } from "~/components/ui/progress"
import { formatJobError } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobAction, useJobs } from "~/features/jobs/queries"
import type { ColoringBook, Job } from "~/lib/api/types"
import { cn } from "~/lib/utils"

type PipelineStepId = "guide" | "pages" | "cover" | "export"

const STEP_ORDER: PipelineStepId[] = ["guide", "pages", "cover", "export"]

function inferStep(job: Job): PipelineStepId {
  const msg = (job.message ?? "").toLowerCase()
  if (msg.includes("pdf")) return "export"
  if (msg.includes("capa") || msg.includes("título") || msg.includes("sinopse")) return "cover"
  if (msg.includes("ilustrando") || msg.includes("página")) return "pages"
  return "guide"
}

/**
 * Live pipeline tracker shown while `coloring.autopilot` is running/queued/paused,
 * mapping each pipeline step directly to the stage where the AI is generating content.
 */
export function AutopilotPipelineBanner({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const { data: jobs } = useJobs(book.id)
  const action = useJobAction()

  const autopilotJob = (jobs ?? []).find(
    (job) => job.type === "coloring.autopilot" && !TERMINAL.has(job.status),
  )
  if (!autopilotJob) return null

  const run = (kind: "pause" | "resume" | "cancel") =>
    action.mutate({ id: autopilotJob.id, action: kind }, { onError: (e) => toast.error(e.message) })

  const activeStep = inferStep(autopilotJob)
  const activeIdx = STEP_ORDER.indexOf(activeStep)
  const pct = Math.round(autopilotJob.progress * 100)
  const donePages = book.pages.filter((p) => p.status === "done").length
  const canPause =
    (autopilotJob.status === "queued" || autopilotJob.status === "running") &&
    !autopilotJob.pause_requested
  const canResume = autopilotJob.status === "paused" || autopilotJob.pause_requested
  const note = autopilotJob.cancel_requested
    ? t("jobs.cancelling")
    : autopilotJob.pause_requested
      ? t("jobs.pausing")
      : null

  const steps: { id: PipelineStepId; label: string; detail: string; to: string }[] = [
    {
      id: "guide",
      label: t("stages.identity"),
      detail: `${book.characters.length} pers. · ${book.pages.length} cenas`,
      to: `/p/${book.id}/identity`,
    },
    {
      id: "pages",
      label: t("stages.pages"),
      detail: `${donePages}/${book.pages.length}`,
      to: `/p/${book.id}/pages`,
    },
    {
      id: "cover",
      label: t("stages.cover"),
      detail: book.cover.revision_id ? t("coloring.hub.has") : t("coloring.status.pending"),
      to: `/p/${book.id}/pages#cover`,
    },
    {
      id: "export",
      label: t("stages.export"),
      detail: "PDF",
      to: `/p/${book.id}/export`,
    },
  ]

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col gap-4 rounded-xl border border-mint-deep bg-mint-soft/75 p-4 sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <HugeiconsIcon
            icon={Loading03Icon}
            size={16}
            strokeWidth={2}
            className={cn(
              "shrink-0 text-deep",
              autopilotJob.status === "running" && "animate-spin",
            )}
            aria-hidden
          />
          <span className="font-semibold text-sm text-ink">{t("coloring.autopilot.title")}</span>
          <Badge variant="secondary">{t(`jobs.status.${autopilotJob.status}`)}</Badge>
        </div>

        <div className="flex items-center gap-2">
          <span className="font-medium text-xs text-ink-soft tabular">{pct}%</span>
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
          {!autopilotJob.cancel_requested && (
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

      <Progress value={pct} aria-label={t("coloring.autopilot.title")} />

      <p className="text-xs text-ink-soft">
        {formatJobError(autopilotJob.error) ?? note ?? autopilotJob.message}
      </p>

      <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((step, index) => {
          const isDone = index < activeIdx
          const isCurrent = index === activeIdx
          return (
            <li key={step.id}>
              <Link
                to={step.to}
                className={cn(
                  "flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-xs transition-colors",
                  isCurrent
                    ? "border-deep bg-deep text-on-deep"
                    : isDone
                      ? "border-mint-deep bg-surface text-ink hover:bg-mint/40"
                      : "border-border/80 bg-surface/60 text-ink-soft hover:text-ink",
                )}
              >
                <span className="flex min-w-0 items-center gap-2 font-medium">
                  {isDone ? (
                    <HugeiconsIcon
                      icon={Tick02Icon}
                      size={13}
                      strokeWidth={2.4}
                      className="shrink-0 text-deep"
                      aria-hidden
                    />
                  ) : (
                    <span className="tabular opacity-75">{index + 1}.</span>
                  )}
                  <span className="truncate">{step.label}</span>
                </span>
                <span className="shrink-0 tabular opacity-80">{step.detail}</span>
              </Link>
            </li>
          )
        })}
      </ol>
    </div>
  )
}
