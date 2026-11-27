import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemFooter,
  ItemGroup,
  ItemTitle,
} from "~/components/ui/item"
import { Progress } from "~/components/ui/progress"
import type { Job } from "~/lib/api/types"
import { formatJobError, useJobLabel } from "./InlineJobStatus"
import { TERMINAL, useJobAction, useJobEvents, useJobs } from "./queries"

export function JobsPanel({ publicationId }: { publicationId?: string }) {
  const { t } = useTranslation()
  const { data: jobs, isPending } = useJobs(publicationId)
  useJobEvents(publicationId)

  return (
    <section aria-labelledby="jobs-title" className="flex flex-col gap-3">
      <h2
        id="jobs-title"
        className="font-semibold text-muted-foreground text-xs uppercase tracking-widest"
      >
        {t("jobs.title")}
      </h2>
      {isPending ? (
        <p className="text-muted-foreground text-sm">{t("common.loading")}</p>
      ) : !jobs?.length ? (
        <p className="text-muted-foreground text-sm">{t("jobs.empty")}</p>
      ) : (
        <ItemGroup className="gap-2">
          {jobs.slice(0, 20).map((job) => (
            <JobItem key={job.id} job={job} />
          ))}
        </ItemGroup>
      )}
    </section>
  )
}

function JobItem({ job }: { job: Job }) {
  const { t } = useTranslation()
  const labelOf = useJobLabel()
  const action = useJobAction()
  const run = (kind: "pause" | "resume" | "cancel") =>
    action.mutate({ id: job.id, action: kind }, { onError: (e) => toast.error(e.message) })
  const active = !TERMINAL.has(job.status)
  const canPause = (job.status === "queued" || job.status === "running") && !job.pause_requested
  const canResume = job.status === "paused" || job.pause_requested
  const note = job.cancel_requested
    ? t("jobs.cancelling")
    : job.pause_requested
      ? t("jobs.pausing")
      : null
  const label = labelOf(job.type)

  return (
    <Item variant="outline" size="sm" role="listitem">
      <ItemContent className="min-w-0">
        <ItemTitle className="truncate text-sm">{label}</ItemTitle>
        <ItemDescription aria-live="polite">
          {formatJobError(job.error) ?? note ?? job.message}
        </ItemDescription>
      </ItemContent>
      <ItemActions>
        <Badge variant={job.status === "failed" ? "destructive" : "secondary"}>
          {t(`jobs.status.${job.status}`)}
        </Badge>
      </ItemActions>
      {active && (
        <ItemFooter className="flex-col items-stretch gap-2">
          <Progress value={Math.round(job.progress * 100)} aria-label={label} />
          <div className="flex gap-2">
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
        </ItemFooter>
      )}
    </Item>
  )
}
