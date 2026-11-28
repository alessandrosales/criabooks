import { Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"
import { Link, useNavigate } from "react-router"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { HubCard, PHOTOS } from "~/features/hub/Hub"
import type { ColoringBook } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { JobButton } from "./components"
import { guideProgress } from "./stages/IdentityStage"

export type ColoringStageKey = "identity" | "pages" | "export"

export type ColoringWorkTarget = "default" | "guide"

const STAGE_PHOTO: Record<ColoringStageKey, string> = {
  identity: PHOTOS.sketchbook,
  pages: PHOTOS.shavings,
  export: PHOTOS.printStudio,
}

function Go({
  to,
  children,
  variant = "default",
}: {
  to: string
  children: ReactNode
  variant?: "default" | "outline"
}) {
  return (
    <Link to={to} className={buttonVariants({ variant, size: "sm" })}>
      {children}
      <Arrow />
    </Link>
  )
}

function Jump({
  onClick,
  children,
  variant = "outline",
}: {
  onClick: () => void
  children: ReactNode
  variant?: "default" | "outline"
}) {
  return (
    <Button type="button" variant={variant} size="sm" onClick={onClick}>
      {children}
      <Arrow />
    </Button>
  )
}

/** Title and context copy of each stage hub. */
export function useHubCopy(stage: ColoringStageKey) {
  const { t } = useTranslation()
  return {
    title: t(`coloring.hub.${stage}.title`),
    lede: t(`coloring.hub.${stage}.lede`),
  }
}

/** The decision cards of a stage, computed from the book's state. */
export function HubCards({
  stage,
  book,
  onOpenWork,
}: {
  stage: ColoringStageKey
  book: ColoringBook
  onOpenWork: (target?: ColoringWorkTarget) => void
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const p = (s: string) => `/p/${book.id}/${s}`
  const done = book.pages.filter((x) => x.status === "done").length
  const pending = book.pages.filter((x) => x.status === "pending" || x.status === "error").length
  const sheets = book.characters.filter((c) => c.sheet_revision_id).length
  const hasCharacters = book.characters.length > 0
  const allSheetsReady = hasCharacters && sheets === book.characters.length
  const hasOutline =
    book.pages.length > 0 && book.pages.some((page) => page.prompt.trim().length > 0)
  const canAutopilot = book.briefing_ready && allSheetsReady && hasOutline
  const photo = STAGE_PHOTO[stage]
  const status = (text: string) => <Badge variant="outline">{text}</Badge>

  switch (stage) {
    case "identity": {
      const guide = guideProgress(book)
      const doneSteps = guide.steps.filter((x) => x.done).length
      const started = doneSteps > 0
      return (
        <>
          <HubCard
            featured
            tone={guide.complete ? "cream" : "mint"}
            photo={photo}
            title={t("coloring.guide.title")}
            status={status(
              t("coloring.guide.progress", { done: doneSteps, total: guide.steps.length }),
            )}
            actions={
              <Jump onClick={() => onOpenWork("guide")} variant="default">
                {guide.complete
                  ? t("coloring.guide.review")
                  : started
                    ? t("coloring.guide.continue", {
                        step: t(`coloring.guide.steps.${guide.current}.title`),
                      })
                    : t("coloring.guide.create")}
              </Jump>
            }
          >
            <ol className="mt-1 flex flex-col gap-2">
              {guide.steps.map((x, i) => (
                <li key={x.key} className="flex items-center gap-2.5">
                  <span
                    className={cn(
                      "inline-flex size-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold",
                      x.done ? "bg-deep text-on-deep" : "border border-border bg-surface text-ink",
                    )}
                  >
                    {x.done ? (
                      <HugeiconsIcon icon={Tick02Icon} size={11} strokeWidth={2.6} aria-hidden />
                    ) : (
                      i + 1
                    )}
                  </span>
                  <span className={cn(x.done && "text-ink")}>
                    {t(`coloring.guide.steps.${x.key}.title`)}
                    {x.key === "cast" && book.characters.length > 0
                      ? ` · ${t("coloring.hub.castCount", { count: book.characters.length, sheets })}`
                      : ""}
                    {x.key === "outline" && book.pages.length > 0
                      ? ` · ${t("common.pages", { count: book.pages.length })}`
                      : ""}
                  </span>
                </li>
              ))}
            </ol>
          </HubCard>

          <HubCard
            tone="deep"
            title={t("coloring.autopilot.title")}
            status={status(
              book.pages.length
                ? t("coloring.autopilot.progress", { done, total: book.pages.length })
                : t("coloring.autopilot.idle"),
            )}
            actions={
              <JobButton
                publicationId={book.id}
                job="autopilot"
                payload={{ resume: true }}
                variant="default"
                disabled={!canAutopilot}
                onStarted={() => void navigate(p("pages"))}
              >
                {t("coloring.autopilot.full")}
              </JobButton>
            }
          >
            {canAutopilot ? t("coloring.autopilot.hint") : t("coloring.guide.autopilotLocked")}
          </HubCard>
        </>
      )
    }
    case "pages":
      return (
        <>
          {pending > 0 ? (
            <HubCard
              featured
              tone="mint"
              photo={photo}
              title={t("coloring.hub.pages.pendingTitle", { count: pending })}
              actions={
                <JobButton publicationId={book.id} job="pages" variant="default" size="default">
                  {t("coloring.pages.generatePending", { count: pending })}
                </JobButton>
              }
            >
              {t("coloring.hub.pages.pendingBody")}
            </HubCard>
          ) : (
            <HubCard
              featured
              tone="mint"
              photo={photo}
              title={
                book.pages.length ? t("coloring.hub.pages.doneTitle") : t("coloring.pages.empty")
              }
              actions={
                book.pages.length ? (
                  <Go to={p("cover")}>{t("coloring.hub.goCover")}</Go>
                ) : (
                  <Go to={p("identity")}>{t("coloring.hub.goIdentity")}</Go>
                )
              }
            >
              {t("coloring.pages.summary", { done, total: book.pages.length })}
            </HubCard>
          )}
          <HubCard
            tone="cream"
            title={t("coloring.hub.pages.gridTitle")}
            status={status(`${done}/${book.pages.length}`)}
            actions={<Jump onClick={() => onOpenWork()}>{t("coloring.hub.see")}</Jump>}
          >
            {t("coloring.hub.pages.gridBody")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("coloring.hub.pages.reviewTitle")}
            actions={
              <JobButton publicationId={book.id} job="review" disabled={done === 0}>
                {t("coloring.review.startReview")}
              </JobButton>
            }
          >
            {t("coloring.hub.pages.reviewBody")}
          </HubCard>
        </>
      )
    case "export":
      return (
        <>
          <HubCard
            featured
            tone="mint"
            photo={photo}
            title={t("coloring.hub.export.previewTitle")}
            actions={
              <JobButton
                publicationId={book.id}
                job="export"
                payload={{ what: "book" }}
                variant="default"
                size="default"
                disabled={done === 0}
              >
                {t("coloring.export.preview")}
              </JobButton>
            }
          >
            {t("coloring.hub.export.previewBody")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("coloring.export.interior")}
            actions={
              <JobButton
                publicationId={book.id}
                job="export"
                payload={{ what: "interior" }}
                disabled={done === 0}
              >
                {t("coloring.hub.export.make")}
              </JobButton>
            }
          >
            {t("coloring.hub.export.interiorBody")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("coloring.export.cover")}
            actions={
              <JobButton
                publicationId={book.id}
                job="export"
                payload={{ what: "cover" }}
                disabled={!book.cover.revision_id}
              >
                {t("coloring.hub.export.make")}
              </JobButton>
            }
          >
            {t("coloring.hub.export.coverBody")}
          </HubCard>
          <HubCard
            tone="deep"
            title={t("coloring.export.history")}
            status={status(String(book.exports.length))}
            actions={<Jump onClick={onOpenWork}>{t("coloring.hub.see")}</Jump>}
          >
            {t("coloring.hub.export.historyBody")}
          </HubCard>
        </>
      )
  }
}
