import { Activity01Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"
import { NavLink, Outlet, useParams } from "react-router"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "~/components/ui/sheet"
import { JobsPanel, useJobsSummary } from "~/features/jobs/JobsPanel"
import { useJobEvents, useJobs } from "~/features/jobs/queries"
import { useKindMap } from "~/features/kinds/queries"
import { QueryState } from "~/features/shell/QueryState"
import type { Kind, PublicationTree } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { usePublication, useSetStage } from "./queries"

/** Step 0 (before the Kind's own stages): the book type, switchable while the book is empty. */
export const KIND_STEP = "kind"

export type PublicationContext = {
  publication: PublicationTree
  kind: Kind | undefined
  stages: string[]
  stageIndex: number
}

export function PublicationLayout() {
  const { t } = useTranslation()
  const { id = "", stage: currentRoute } = useParams()
  const publication = usePublication(id)
  const jobs = useJobs(id)
  useJobEvents(id || undefined)
  const kinds = useKindMap()
  const setStage = useSetStage(id)
  const pub = publication.data
  const kind = pub ? kinds[pub.kind] : undefined
  const stages = kind?.stages ?? (pub ? [pub.current_stage] : [])
  const onKindStep = currentRoute === KIND_STEP
  const activeIndex = onKindStep ? -1 : Math.max(0, stages.indexOf(currentRoute ?? ""))
  const jobsSummary = useJobsSummary(id)
  const runningCount =
    jobs.data?.filter((j) => j.status === "queued" || j.status === "running").length ?? 0

  return (
    <QueryState
      isPending={publication.isPending}
      error={publication.error}
      onRetry={() => void publication.refetch()}
    >
      {pub && (
        <div className="flex flex-col gap-6">
          <header className="sticky top-14 z-10 -mx-4 -mt-6 flex flex-wrap items-center justify-between gap-3 border-b border-border/70 bg-paper/95 px-4 py-3 backdrop-blur-md lg:-mx-6 lg:px-6">
            <nav aria-label={t("stages.nav")} className="-mx-1 min-w-0 flex-1 overflow-x-auto">
              <ol className="flex w-max items-center gap-1.5 px-1">
                <li className="flex items-center gap-1.5">
                  <NavLink
                    to={`/p/${pub.id}/${KIND_STEP}`}
                    className={cn(
                      "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
                      onKindStep
                        ? "border-deep bg-deep text-on-deep"
                        : "border-mint-deep bg-mint-soft text-deep hover:bg-mint",
                    )}
                  >
                    {!onKindStep && (
                      <HugeiconsIcon icon={Tick02Icon} size={13} strokeWidth={2.2} aria-hidden />
                    )}
                    {kind?.label ?? t(`stages.${KIND_STEP}`)}
                  </NavLink>
                  <span aria-hidden className="h-px w-4 bg-deep/40" />
                </li>
                {stages.map((stage, index) => {
                  const done = activeIndex > index
                  const active = activeIndex === index
                  return (
                    <li key={stage} className="flex items-center gap-1.5">
                      <NavLink
                        to={`/p/${pub.id}/${stage}`}
                        onClick={() => stage !== pub.current_stage && setStage.mutate(stage)}
                        className={cn(
                          "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
                          active
                            ? "border-deep bg-deep text-on-deep"
                            : done
                              ? "border-mint-deep bg-mint-soft text-deep hover:bg-mint"
                              : "border-border bg-surface text-ink-soft hover:text-ink",
                        )}
                      >
                        {done ? (
                          <HugeiconsIcon
                            icon={Tick02Icon}
                            size={13}
                            strokeWidth={2.2}
                            aria-hidden
                          />
                        ) : (
                          <span className="tabular opacity-75">{index + 1}</span>
                        )}
                        {t(`stages.${stage}`)}
                      </NavLink>
                      {index < stages.length - 1 && (
                        <span
                          aria-hidden
                          className={cn("h-px w-4", done ? "bg-deep/40" : "bg-border")}
                        />
                      )}
                    </li>
                  )
                })}
              </ol>
            </nav>

            <Sheet>
              <SheetTrigger
                render={
                  <Button
                    variant={runningCount > 0 ? "secondary" : "outline"}
                    size="sm"
                    className="shrink-0 gap-1.5"
                  />
                }
              >
                <HugeiconsIcon icon={Activity01Icon} size={15} strokeWidth={1.9} aria-hidden />
                {t("jobs.title")}
                {runningCount > 0 && (
                  <Badge variant="default" className="ml-0.5 px-1.5 py-0 text-[10px]">
                    {runningCount}
                  </Badge>
                )}
              </SheetTrigger>
              <SheetContent side="right" className="w-full max-w-md overflow-y-auto bg-paper">
                <SheetHeader className="border-b pb-4">
                  <SheetTitle>{t("jobs.title")}</SheetTitle>
                  <SheetDescription>{jobsSummary}</SheetDescription>
                </SheetHeader>
                <div className="px-4 pt-2 pb-6">
                  <JobsPanel publicationId={pub.id} showTitle={false} />
                </div>
              </SheetContent>
            </Sheet>
          </header>

          <section className="min-w-0">
            <Outlet
              context={
                {
                  publication: pub,
                  kind,
                  stages,
                  stageIndex: Math.max(0, activeIndex),
                } satisfies PublicationContext
              }
            />
          </section>
        </div>
      )}
    </QueryState>
  )
}
