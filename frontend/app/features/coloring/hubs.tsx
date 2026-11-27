import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"
import { Link, useNavigate } from "react-router"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { HubCard, PHOTOS } from "~/features/hub/Hub"
import type { ColoringBook } from "~/lib/api/types"
import { JobButton } from "./components"

export type ColoringStageKey = "identity" | "pages" | "export"

export type ColoringWorkTarget = "default" | "anchor" | "bible" | "cast" | "outline"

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
      const hasBible = Boolean(book.bible)
      const hasAnchor = Boolean(book.anchor_revision_id)
      const activeStep = !hasAnchor ? 2 : !hasOutline ? 3 : !allSheetsReady ? 4 : 5

      return (
        <>
          <HubCard
            step={1}
            done={hasBible}
            tone="cream"
            title={t("coloring.bible.title")}
            status={status(hasBible ? t("coloring.hub.has") : t("coloring.hub.optional"))}
            actions={<Jump onClick={() => onOpenWork("bible")}>{t("library.open")}</Jump>}
          >
            {t("coloring.bible.hint")}
          </HubCard>

          <HubCard
            step={2}
            done={hasAnchor}
            tone={activeStep === 2 ? "mint" : "cream"}
            title={t("coloring.anchor.title")}
            status={status(hasAnchor ? t("coloring.hub.has") : t("coloring.status.pending"))}
            actions={
              <Jump
                onClick={() => onOpenWork("anchor")}
                variant={activeStep === 2 ? "default" : "outline"}
              >
                {t("library.open")}
              </Jump>
            }
          >
            {t("coloring.anchor.hint")}
          </HubCard>

          <HubCard
            step={3}
            done={hasOutline}
            tone={activeStep === 3 ? "mint" : "cream"}
            title={t("coloring.outline.title")}
            status={status(
              book.pages.length > 0
                ? t("common.pages", { count: book.pages.length })
                : t("coloring.status.pending"),
            )}
            actions={
              <Jump
                onClick={() => onOpenWork("outline")}
                variant={activeStep === 3 ? "default" : "outline"}
              >
                {t("library.open")}
              </Jump>
            }
          >
            {book.briefing_ready ? t("coloring.outline.hint") : t("coloring.outline.needBriefing")}
          </HubCard>

          <HubCard
            step={4}
            done={allSheetsReady}
            tone={activeStep === 4 ? "mint" : "cream"}
            title={t("coloring.cast.title")}
            status={status(t("coloring.hub.castCount", { count: book.characters.length, sheets }))}
            actions={
              <Jump
                onClick={() => onOpenWork("cast")}
                variant={activeStep === 4 ? "default" : "outline"}
              >
                {t("library.open")}
              </Jump>
            }
          >
            {t("coloring.hub.castBody")}
          </HubCard>

          {canAutopilot && (
            <HubCard
              step={5}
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
                  onStarted={() => void navigate(p("pages"))}
                >
                  {t("coloring.autopilot.full")}
                </JobButton>
              }
            >
              {t("coloring.autopilot.hint")}
            </HubCard>
          )}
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
            title={t("coloring.review.lines")}
            actions={
              <Go to={p("review")} variant="outline">
                {t("coloring.hub.goReview")}
              </Go>
            }
          >
            {t("coloring.hub.pages.linesBody")}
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
