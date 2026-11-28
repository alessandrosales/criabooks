import { Download01Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate, useOutletContext } from "react-router"

import { ExportHistory } from "~/features/guide/ExportHistory"
import { GuideHubCard, guideState } from "~/features/guide/GuideWizard"
import { useKindJobLabels, useKindText } from "~/features/guide/kindText"
import { Hub, HubCard, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import type { ComicBook } from "~/lib/api/types"
import {
  ComicGuide,
  ComicGuideGenerateButton,
  ComicJobButton,
  useComicGuideSteps,
} from "./ComicGuide"
import { type ComicEditTarget, ComicPageDialog, ComicPagesWork } from "./ComicPages"
import { useComicBook } from "./queries"

export type ComicStageKey = "identity" | "pages" | "export"

const STAGES: readonly ComicStageKey[] = ["identity", "pages", "export"]

export function isComicStage(stage: string): stage is ComicStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

/** Comics stage, following the coloring book flow: guide → pages (edit + AI review) → export. */
export function ComicStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: ComicStageKey
}) {
  const { t } = useTranslation()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = useComicBook(publicationId)
  const kt = useKindText("comics", book.data?.kind ?? "")
  const jobLabels = useKindJobLabels("comics", book.data?.kind ?? "", [
    "concept",
    "bible",
    "script",
    "anchor",
    "sheet",
  ])
  const [guideOpen, setGuideOpen] = useState(false)
  const [edit, setEdit] = useState<ComicEditTarget | null>(null)
  const [lastStage, setLastStage] = useState<ComicStageKey>(stage)

  if (stage !== lastStage) {
    setLastStage(stage)
    setGuideOpen(false)
  }

  const prevStage = stages[stageIndex - 1]
  const nextStage = stages[stageIndex + 1]
  const footerNav = (
    <StepFooterNav
      prev={
        prevStage
          ? { to: `/p/${publicationId}/${prevStage}`, label: t(`stages.${prevStage}`) }
          : undefined
      }
      next={
        nextStage
          ? {
              to: `/p/${publicationId}/${nextStage}`,
              label: t("briefing.hub.nextAction", { stage: t(`stages.${nextStage}`) }),
            }
          : undefined
      }
    />
  )

  const header = (title: string, lede: string) => (
    <header className="flex flex-col gap-1.5">
      <h1 className="font-heading font-semibold text-2xl text-ink leading-[1.1] tracking-[-0.025em] sm:text-3xl">
        {title}
      </h1>
      <p className="max-w-2xl text-ink-soft text-sm leading-relaxed sm:text-base">{lede}</p>
    </header>
  )

  return (
    <QueryState isPending={book.isPending} error={book.error} onRetry={() => void book.refetch()}>
      {book.data && (
        <>
          {stage === "identity" && guideOpen ? (
            <div className="flex flex-col gap-6">
              <StepBackBar
                title={t("guide.title")}
                subtitle={kt("lede", { unit: book.data.unit_label })}
                onBack={() => setGuideOpen(false)}
                actions={<ComicGuideGenerateButton book={book.data} />}
              />
              <ComicGuide
                book={book.data}
                onExit={() => setGuideOpen(false)}
                onEditPage={(page) => setEdit({ page, instruction: "" })}
              />
            </div>
          ) : stage === "identity" ? (
            <div className="flex flex-col gap-8">
              <InlineJobStatus publicationId={book.data.id} labels={jobLabels} />
              <Hub
                title={t("comics.hub.identity.title")}
                lede={t("comics.hub.identity.lede")}
                next={t("coloring.hub.nextMove")}
                motionKey="comic-identity"
              >
                <GuideHub book={book.data} onOpen={() => setGuideOpen(true)} />
              </Hub>
              {footerNav}
            </div>
          ) : (
            <div className="flex flex-col gap-6">
              {header(t(`comics.hub.${stage}.title`), t(`comics.hub.${stage}.lede`))}
              {stage === "pages" ? (
                <ComicPagesWork book={book.data} onEdit={setEdit} />
              ) : (
                <ExportWork book={book.data} />
              )}
              {footerNav}
            </div>
          )}
          {edit && (
            <ComicPageDialog
              key={edit.page.id}
              book={book.data}
              page={book.data.pages.find((p) => p.id === edit.page.id) ?? edit.page}
              initialInstruction={edit.instruction}
              onClose={() => setEdit(null)}
            />
          )}
        </>
      )}
    </QueryState>
  )
}

function GuideHub({ book, onOpen }: { book: ComicBook; onOpen: () => void }) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const kt = useKindText("comics", book.kind)
  const steps = useComicGuideSteps(book)
  const { complete } = guideState(steps)
  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.length - done
  return (
    <>
      <GuideHubCard
        steps={steps}
        photo={PHOTOS.sketchbook}
        title={t("guide.title")}
        onOpen={onOpen}
      />
      {complete ? (
        <HubCard
          tone="deep"
          title={t("coloring.autopilot.title")}
          status={
            <span className="inline-flex items-center rounded-full border border-current/25 px-2.5 py-0.5 text-xs tabular">
              {book.pages.length
                ? t("coloring.autopilot.progress", { done, total: book.pages.length })
                : t("coloring.autopilot.idle")}
            </span>
          }
          actions={
            <ComicJobButton
              book={book}
              job="pages"
              payload={{ only_pending: pending > 0, use_ai: true }}
              variant="default"
              disabled={book.pages.length === 0}
              onStarted={() => void navigate(`/p/${book.id}/pages`)}
            >
              {t("coloring.autopilot.full")}
            </ComicJobButton>
          }
        >
          {t("guide.autopilotHint")}
        </HubCard>
      ) : (
        <HubCard
          tone="deep"
          title={t("guide.generateCardTitle")}
          actions={<ComicGuideGenerateButton book={book} />}
        >
          {book.briefing_ready ? kt("generateHint") : t("guide.needBriefing")}
        </HubCard>
      )}
    </>
  )
}

function ExportWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const done = book.pages.filter((p) => p.status === "done").length
  const digital = book.kind === "webtoon" ? "webtoon_strip" : "epub_fxl"
  return (
    <div className="flex flex-col gap-6">
      <InlineJobStatus publicationId={book.id} types={["comics.export"]} />
      <div className="grid gap-4 md:grid-cols-2">
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.printStudio}
          title={
            book.kind === "webtoon" ? t("comics.export.webtoonTitle") : t("comics.export.epubTitle")
          }
          actions={
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: digital }}
              variant="default"
              disabled={done === 0}
            >
              <HugeiconsIcon icon={Download01Icon} size={16} strokeWidth={1.9} aria-hidden />
              {book.kind === "webtoon"
                ? t("comics.export.webtoonAction")
                : t("comics.export.epubAction")}
            </ComicJobButton>
          }
        >
          {book.kind === "webtoon" ? t("comics.export.webtoonBody") : t("comics.export.epubBody")}
        </HubCard>
        <HubCard
          tone="cream"
          title={t("comics.export.pdfAction")}
          actions={
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: "pdf" }}
              disabled={done === 0}
            >
              {t("coloring.hub.export.make")}
            </ComicJobButton>
          }
        >
          {kt("pdfBody")}
        </HubCard>
      </div>
      <ExportHistory exports={book.exports} />
    </div>
  )
}
