import { type ReactNode, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate, useOutletContext } from "react-router"

import {
  buildGeometrySpecs,
  ExportCoverCard,
  ExportWorkspace,
} from "~/features/guide/ExportWorkspace"
import { GuideHubCard, guideState } from "~/features/guide/GuideWizard"
import { useKindJobLabels, useKindText } from "~/features/guide/kindText"
import { Hub, HubCard, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { ComicBook } from "~/lib/api/types"
import {
  ComicGuide,
  ComicGuideGenerateButton,
  ComicJobButton,
  useComicGuideSteps,
} from "./ComicGuide"
import { type ComicEditTarget, ComicPageDialog, ComicPagesWork } from "./ComicPages"
import {
  useComicBook,
  useComicCoverGeometry,
  useComicPreflight,
  useSetComicCover,
  useStartComicJob,
} from "./queries"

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

function buildComicBookPages(book: ComicBook): ReactNode[] {
  return book.pages.map((page) => (
    <div key={page.id} className="flex h-full flex-col items-center justify-between gap-2">
      <div className="flex min-h-0 w-full flex-1 items-center justify-center overflow-hidden">
        {page.art_revision_id ? (
          <img
            src={revisionUrl(page.art_revision_id)}
            alt={page.title || `Página ${page.index}`}
            draggable={false}
            className="pointer-events-none max-h-full max-w-full object-contain"
          />
        ) : (
          <span className="text-muted-foreground text-xs">Página ainda sem ilustração</span>
        )}
      </div>
      {page.title && (
        <p className="w-full truncate text-center font-serif text-[#6e6559] text-xs">
          {page.title}
        </p>
      )}
    </div>
  ))
}

function ExportWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const geometry = useComicCoverGeometry(book.id)
  const preflight = useComicPreflight(book.id)
  const saveCover = useSetComicCover(book.id)
  const startJob = useStartComicJob(book.id)

  const g = geometry.data
  const donePages = book.pages.filter((p) => p.status === "done" && p.art_revision_id).length
  const totalPages = book.pages.length
  const hasPages = donePages > 0
  const allPagesDone = totalPages > 0 && donePages === totalPages
  const hasCover = Boolean(book.cover.revision_id)
  const preflightErrors = preflight.data?.errors ?? []
  const preflightOk = !preflight.isPending && !preflight.isError && preflightErrors.length === 0
  const digital = book.kind === "webtoon" ? "webtoon_strip" : "epub_fxl"

  const bookTitle = book.cover.title.trim() || book.title
  const coverImageUrl = book.cover.revision_id ? revisionUrl(book.cover.revision_id) : undefined
  const blurb =
    book.synopsis.trim() || `${bookTitle} — ${donePages} páginas ilustradas prontas para leitura.`
  const discretePages = useMemo(() => buildComicBookPages(book), [book])

  const checklist = [
    {
      id: "pages",
      ok: allPagesDone,
      label: t("coloring.export.checkPages", { done: donePages, total: totalPages }),
      to: `/p/${book.id}/pages`,
    },
    {
      id: "cover",
      ok: hasCover,
      label: hasCover ? t("coloring.export.checkCoverOk") : t("coloring.export.checkCoverMissing"),
      to: "#cover",
    },
    {
      id: "preflight",
      ok: preflightOk,
      label: preflight.isPending
        ? t("common.loading")
        : preflight.isError
          ? "Erro ao validar pré-impressão"
          : preflightOk
            ? t("coloring.review.ready")
            : t("coloring.review.blocking", { count: preflightErrors.length }),
      to: `/p/${book.id}/pages`,
    },
  ]

  const specs = buildGeometrySpecs(g, t, [
    { label: "Direção de leitura", value: book.reading_direction.toUpperCase() },
    { label: "Retícula", value: book.screentone ? "Ativa" : "Desligada" },
  ])

  return (
    <ExportWorkspace
      publicationId={book.id}
      jobTypes={["comics.export", "comics.cover"]}
      checklist={checklist}
      checklistError={preflight.error?.message ?? null}
      issues={preflightErrors}
      specsTitle={t("coloring.export.geometry")}
      specsDescription={g?.profile_name}
      specs={specs}
      specsPending={geometry.isPending}
      specsError={geometry.error?.message ?? null}
      exports={book.exports}
      filesHint={t("coloring.export.strictHint")}
      files={
        <>
          <div className="flex flex-wrap gap-2">
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "book" }}
              variant="default"
              disabled={!hasPages}
            >
              {t("coloring.export.preview")}
            </ComicJobButton>
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "interior" }}
              disabled={!hasPages}
            >
              {t("coloring.export.interior")}
            </ComicJobButton>
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "cover" }}
              disabled={!hasCover}
            >
              {t("coloring.export.cover")}
            </ComicJobButton>
          </div>
          {g?.pdfx_available && (
            <div className="flex flex-wrap gap-2">
              <ComicJobButton
                book={book}
                job="export"
                payload={{ channel: "pdf", what: "interior", pdfx: true }}
                disabled={!hasPages}
              >
                {t("coloring.export.interiorPdfx")}
              </ComicJobButton>
              <ComicJobButton
                book={book}
                job="export"
                payload={{ channel: "pdf", what: "cover", pdfx: true }}
                disabled={!hasCover}
              >
                {t("coloring.export.coverPdfx")}
              </ComicJobButton>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <ComicJobButton
              book={book}
              job="export"
              payload={{ channel: digital }}
              disabled={!hasPages}
            >
              {book.kind === "webtoon"
                ? t("comics.export.webtoonAction")
                : t("comics.export.epubAction")}
            </ComicJobButton>
          </div>
        </>
      }
      coverSection={
        <ExportCoverCard
          publicationId={book.id}
          bookTitle={book.title}
          cover={book.cover}
          saving={saveCover.isPending}
          generating={startJob.isPending}
          onSave={(body) => saveCover.mutate(body)}
          onGenerate={() => startJob.mutate({ job: "cover" })}
        />
      }
      preview={{
        title: bookTitle,
        blurb,
        synopsis: book.synopsis || undefined,
        coverImageUrl,
        pages: discretePages,
        disabled: !hasPages && !hasCover,
      }}
    />
  )
}
