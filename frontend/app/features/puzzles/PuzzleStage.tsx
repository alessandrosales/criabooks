import { Add01Icon, Delete02Icon, SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useCallback, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useNavigate, useOutletContext } from "react-router"
import { toast } from "sonner"

import { AiBusyImage, AiBusyRegion } from "~/components/ai-busy"
import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "~/components/ui/dialog"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { Spinner } from "~/components/ui/spinner"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
import { RevisionImage, StatusBadge } from "~/features/coloring/components"
import { type Bible, BiblePanel } from "~/features/guide/BibleForm"
import {
  buildGeometrySpecs,
  ExportCoverCard,
  ExportWorkspace,
} from "~/features/guide/ExportWorkspace"
import { GuideHubCard, type GuideStep, GuideWizard, guideState } from "~/features/guide/GuideWizard"
import { type KindText, useKindText } from "~/features/guide/kindText"
import {
  type AiReview,
  ReviewBadge,
  ReviewSummary,
  useReviewProblems,
} from "~/features/guide/review"
import {
  escapeHtml,
  OutlineModeToggle,
  type OutlineViewMode,
  RichScriptEditor,
} from "~/features/guide/ScriptEditor"
import { Hub, HubCard, HubDetail, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobs } from "~/features/jobs/queries"
import { useKindMap } from "~/features/kinds/queries"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { PuzzleBook, PuzzlePage } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { type CrosswordEntry, PuzzleGridPreview } from "./PuzzleGridPreview"
import {
  type PuzzleJob,
  type PuzzleOutlineDraft,
  useAddPuzzlePage,
  useAddPuzzleSection,
  useDeletePuzzlePage,
  useDeletePuzzleSection,
  usePuzzleBook,
  usePuzzleCoverGeometry,
  usePuzzlePreflight,
  useSavePuzzleOutline,
  useSetPuzzleBible,
  useSetPuzzleCover,
  useStartPuzzleJob,
  useUpdatePuzzlePage,
} from "./queries"

export type PuzzleStageKey = "identity" | "pages" | "export"

const STAGES: readonly PuzzleStageKey[] = ["identity", "pages", "export"]

export function isPuzzleStage(stage: string): stage is PuzzleStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

const EDITABLE_KINDS = new Set(["word_search", "crossword", "papercraft", "dot_to_dot", "planner"])

type GuideKey = "bible" | "outline"
type EditTarget = { page: PuzzlePage; instruction: string }

/** Puzzle/activity stage, following the coloring flow: guide → pages (edit + AI review) → export. */
export function PuzzleStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: PuzzleStageKey
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = usePuzzleBook(publicationId)
  const kt = useKindText("puzzles", book.data?.kind ?? "")
  const [guideOpen, setGuideOpen] = useState(false)
  const [edit, setEdit] = useState<EditTarget | null>(null)
  const [lastStage, setLastStage] = useState<PuzzleStageKey>(stage)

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

  return (
    <QueryState isPending={book.isPending} error={book.error} onRetry={() => void book.refetch()}>
      {book.data && (
        <>
          {stage === "identity" && guideOpen ? (
            <div className="flex flex-col gap-6">
              <StepBackBar
                title={t("guide.titlePuzzles")}
                subtitle={kt("lede")}
                onBack={() => setGuideOpen(false)}
                actions={<GenerateButton book={book.data} />}
              />
              <PuzzleGuide book={book.data} onExit={() => setGuideOpen(false)} />
            </div>
          ) : stage === "identity" ? (
            <div className="flex flex-col gap-8">
              <InlineJobStatus publicationId={book.data.id} />
              <Hub
                title={kt("hubTitle")}
                lede={kt("hubLede")}
                next={t("coloring.hub.nextMove")}
                motionKey="puzzle-identity"
              >
                <GuideHubCard
                  steps={puzzleGuideSteps(book.data, kt)}
                  photo={PHOTOS.sketchbook}
                  title={t("guide.titlePuzzles")}
                  onOpen={() => setGuideOpen(true)}
                />
                {guideState(puzzleGuideSteps(book.data, kt)).complete ? (
                  <HubCard
                    tone="deep"
                    title={t("coloring.autopilot.title")}
                    status={
                      <span className="inline-flex items-center rounded-full border border-current/25 px-2.5 py-0.5 text-xs tabular">
                        {book.data.pages.length
                          ? t("coloring.autopilot.progress", {
                              done: book.data.pages.filter((p) => p.status === "done").length,
                              total: book.data.pages.length,
                            })
                          : t("coloring.autopilot.idle")}
                      </span>
                    }
                    actions={
                      <PuzzleJobButton
                        book={book.data}
                        job="generate"
                        payload={{
                          only_pending: book.data.pages.some((p) => p.status !== "done"),
                          use_llm_clues: true,
                        }}
                        variant="default"
                        disabled={book.data.pages.length === 0}
                        onStarted={() => void navigate(`/p/${book.data.id}/pages`)}
                      >
                        {t("coloring.autopilot.full")}
                      </PuzzleJobButton>
                    }
                  >
                    {t("guide.autopilotHint")}
                  </HubCard>
                ) : (
                  <HubCard
                    tone="deep"
                    title={t("guide.generateCardTitle")}
                    actions={<GenerateButton book={book.data} />}
                  >
                    {book.data.briefing_ready ? kt("generateHint") : t("guide.needBriefing")}
                  </HubCard>
                )}
              </Hub>
              {footerNav}
            </div>
          ) : (
            <div className="flex flex-col gap-6">
              <header className="flex flex-col gap-1.5">
                <h1 className="font-heading font-semibold text-2xl text-ink leading-[1.1] tracking-[-0.025em] sm:text-3xl">
                  {kt(`${stage}.title`)}
                </h1>
                <p className="max-w-2xl text-ink-soft text-sm leading-relaxed sm:text-base">
                  {kt(`${stage}.lede`)}
                </p>
              </header>
              {stage === "pages" ? (
                <PagesWork book={book.data} onEdit={setEdit} />
              ) : (
                <ExportWork book={book.data} />
              )}
              {footerNav}
            </div>
          )}
          {edit && (
            <PuzzlePageDialog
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

/** The guide pages of a puzzle book: concept and rules → page plan. */
function puzzleGuideSteps(book: PuzzleBook, kt: KindText): GuideStep<GuideKey>[] {
  const bible = Boolean(book.bible)
  const outline = book.pages.length > 0
  const step = (key: GuideKey, done: boolean, unlocked: boolean, extra?: string) => ({
    key,
    done,
    unlocked,
    extra,
    title: kt(`steps.${key}.title`),
    hint: kt(`steps.${key}.hint`),
    doneWhen: kt(`steps.${key}.doneWhen`),
  })
  return [
    step("bible", bible, true),
    step(
      "outline",
      outline,
      outline || bible,
      outline ? kt("pageCount", { count: book.pages.length }) : undefined,
    ),
  ]
}

function PuzzleJobButton({
  book,
  job,
  payload,
  children,
  variant = "outline",
  size = "sm",
  disabled,
  busy,
  onStarted,
}: {
  book: PuzzleBook
  job: PuzzleJob
  payload?: Record<string, unknown>
  children: ReactNode
  variant?: "default" | "outline" | "ghost"
  size?: "xs" | "sm" | "default"
  disabled?: boolean
  /** The AI is already producing what this button asks for. */
  busy?: boolean
  onStarted?: () => void
}) {
  const start = useStartPuzzleJob(book.id)
  const working = busy || start.isPending
  return (
    <Button
      variant={variant}
      size={size}
      disabled={disabled || working}
      aria-busy={working || undefined}
      onClick={() => start.mutate({ job, payload }, { onSuccess: () => onStarted?.() })}
    >
      {working && <Spinner className="size-3.5" aria-hidden />}
      {children}
    </Button>
  )
}

function GenerateButton({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  const kt = useKindText("puzzles", book.kind)
  const { complete, done } = guideState(puzzleGuideSteps(book, kt))
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex" />}>
        <PuzzleJobButton
          book={book}
          job="concept"
          payload={{ redo: complete, outline: true }}
          variant={complete ? "outline" : "default"}
          disabled={!book.briefing_ready}
        >
          <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
          {complete
            ? t("guide.generateAgain")
            : done > 0
              ? t("guide.generateMissing")
              : t("guide.generate")}
        </PuzzleJobButton>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">
        {book.briefing_ready ? kt("generateHint") : t("guide.needBriefing")}
      </TooltipContent>
    </Tooltip>
  )
}

function PuzzleGuide({ book, onExit }: { book: PuzzleBook; onExit: () => void }) {
  const kt = useKindText("puzzles", book.kind)
  const setBible = useSetPuzzleBible(book.id)
  const ai = useAiBusy(book.id)
  return (
    <GuideWizard
      steps={puzzleGuideSteps(book, kt)}
      onExit={onExit}
      status={
        <InlineJobStatus
          publicationId={book.id}
          types={["puzzles.concept", "puzzles.bible", "puzzles.outline"]}
        />
      }
      render={(key) =>
        key === "bible" ? (
          <AiBusyRegion busy={ai.isBusy("bible")} label={ai.label("bible")}>
            <BiblePanel
              bible={book.bible as Bible | null}
              saving={setBible.isPending}
              onSave={(bible) => setBible.mutate(bible)}
              labels={{
                logline: kt("logline"),
                loglineHint: kt("loglineHint"),
                rules: kt("rules"),
                beats: kt("beats"),
                beatLabel: kt("beatLabel"),
                addBeat: kt("addBeat"),
                showMoral: false,
              }}
            />
          </AiBusyRegion>
        ) : (
          <PlanPanel book={book} />
        )
      }
    />
  )
}

function PagesWork({ book, onEdit }: { book: PuzzleBook; onEdit: (target: EditTarget) => void }) {
  const { t } = useTranslation()
  const kt = useKindText("puzzles", book.kind)
  const kinds = useKindMap()
  const ai = useAiBusy(book.id)
  const { data: jobs } = useJobs(book.id)
  const problemsOf = useReviewProblems({
    content: kt("review.content"),
    layout: kt("review.layout"),
    validation: kt("review.validation"),
  })
  const reviewActive = (jobs ?? []).some(
    (j) => j.type === "puzzles.review" && !TERMINAL.has(j.status),
  )
  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.filter((p) => p.status === "pending" || p.status === "error").length
  const generated = book.pages.filter((p) => p.puzzle_revision_id)
  const reviewed = generated.filter((p) => p.review)
  const flagged = reviewed.filter((p) => !(p.review as AiReview).ok)

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline" className="tabular">
            {done}/{book.pages.length}
          </Badge>
          <span className="text-muted-foreground text-sm">
            {t("puzzles.pages.summary", { done, total: book.pages.length })}
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {book.pages.length === 0 ? (
            <Link
              to={`/p/${book.id}/identity`}
              className={buttonVariants({ variant: "default", size: "sm" })}
            >
              {t("guide.goGuide")}
              <Arrow />
            </Link>
          ) : (
            <>
              {pending > 0 && (
                <PuzzleJobButton
                  book={book}
                  job="generate"
                  payload={{ only_pending: true, use_llm_clues: true }}
                  variant="default"
                >
                  {t("puzzles.pages.generateAll")}
                </PuzzleJobButton>
              )}
              {done > 0 && (
                <PuzzleJobButton
                  book={book}
                  job="review"
                  variant={pending === 0 && reviewed.length === 0 ? "default" : "outline"}
                  busy={reviewActive}
                >
                  {reviewed.length > 0
                    ? t("coloring.review.recheck")
                    : t("coloring.review.startReview")}
                </PuzzleJobButton>
              )}
              <PuzzleJobButton
                book={book}
                job="generate"
                payload={{ only_pending: false, use_llm_clues: true, use_ai: true }}
                variant="ghost"
              >
                {t("puzzles.pages.regenerateAll")}
              </PuzzleJobButton>
              <Link
                to={`/p/${book.id}/export`}
                className={buttonVariants({ variant: "outline", size: "sm" })}
              >
                {t("coloring.hub.goExport")}
                <Arrow />
              </Link>
            </>
          )}
        </div>
      </div>

      <InlineJobStatus
        publicationId={book.id}
        types={["puzzles.generate", "puzzles.page", "puzzles.page_edit", "puzzles.review"]}
      />

      {!reviewActive && (
        <ReviewSummary
          reviewed={reviewed.length}
          flagged={flagged.length}
          unreviewed={generated.length - reviewed.length}
          okText={kt("review.ok")}
        />
      )}

      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
        {book.pages.map((page) => {
          const review = page.review as AiReview | null
          const problems = [...problemsOf(review), ...(review ? [] : page.validation_issues)]
          const passed = Boolean(review?.ok) && page.status === "done"
          const target = `page:${page.id}`
          const busy = ai.isBusy(target) || page.status === "generating"
          return (
            <li
              key={page.id}
              className={cn(
                "flex h-full flex-col gap-2 border p-3",
                busy && "border-mint-deep",
                problems.length > 0 && "border-destructive/60 bg-destructive/5",
                passed && "border-mint-deep bg-mint-soft/25",
              )}
            >
              <div className="flex items-center justify-between gap-2 text-sm">
                <span className="truncate font-semibold">
                  {page.index}. {page.title}
                </span>
                {busy ? (
                  <StatusBadge status={page.status} />
                ) : (
                  <ReviewBadge
                    passed={passed}
                    problems={problems.length}
                    fallback={<StatusBadge status={page.status} />}
                  />
                )}
              </div>
              <RevisionImage
                revisionId={page.puzzle_revision_id}
                alt={page.title}
                className="aspect-[17/22] w-full border"
                fallback={t("coloring.pages.noArt")}
                busy={busy}
                busyLabel={ai.label(target)}
              />
              <p className="text-muted-foreground text-xs">
                {kinds[page.kind]?.label ?? page.kind}
                {page.theme ? ` · ${page.theme}` : ""}
              </p>
              {problems.length > 0 && (
                <div className="flex flex-col gap-2 rounded-md border border-destructive/30 bg-surface p-2.5 text-xs">
                  <ul className="ml-4 list-disc text-destructive">
                    {problems.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ul>
                  {EDITABLE_KINDS.has(page.kind) && review && !review.error && (
                    <Button
                      size="xs"
                      variant="outline"
                      className="w-fit"
                      onClick={() => onEdit({ page, instruction: problems.join("\n") })}
                    >
                      {kt("fixWithAi")}
                    </Button>
                  )}
                </div>
              )}
              {page.error && <p className="line-clamp-3 text-destructive text-xs">{page.error}</p>}
              <div className="mt-auto flex flex-wrap gap-2">
                <Button size="xs" onClick={() => onEdit({ page, instruction: "" })}>
                  {t("coloring.pages.script")}
                </Button>
                <PuzzleJobButton
                  book={book}
                  job="page"
                  payload={{ page_id: page.id }}
                  size="xs"
                  busy={busy}
                >
                  {page.puzzle_revision_id
                    ? t("coloring.pages.regenerate")
                    : t("coloring.pages.generate")}
                </PuzzleJobButton>
                {page.puzzle_revision_id && (
                  <PuzzleJobButton
                    book={book}
                    job="review"
                    payload={{ page_ids: [page.id] }}
                    size="xs"
                    variant="ghost"
                  >
                    {t("coloring.review.reviewPage")}
                  </PuzzleJobButton>
                )}
              </div>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function PuzzlePageDialog({
  book,
  page,
  initialInstruction,
  onClose,
}: {
  book: PuzzleBook
  page: PuzzlePage
  initialInstruction: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("puzzles", book.kind)
  const start = useStartPuzzleJob(book.id)
  const [instruction, setInstruction] = useState(initialInstruction)
  const canAiEdit = EDITABLE_KINDS.has(page.kind) && Boolean(page.puzzle_revision_id)
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-4xl">
        <DialogHeader>
          <DialogTitle>
            {t("coloring.outline.page", { index: page.index })} · {page.title}
          </DialogTitle>
          <DialogDescription>{kt("dialogHint")}</DialogDescription>
        </DialogHeader>
        <PuzzlePageInspector book={book} page={page} />
        {canAiEdit && (
          <Field className="border-t pt-4">
            <FieldLabel htmlFor="puzzle-change">{t("coloring.pages.changeLabel")}</FieldLabel>
            <Textarea
              id="puzzle-change"
              rows={3}
              value={instruction}
              placeholder={kt("changePlaceholder")}
              onChange={(e) => setInstruction(e.target.value)}
            />
            <FieldDescription>{kt("changeHint")}</FieldDescription>
          </Field>
        )}
        <DialogFooter>
          <Button type="button" variant="ghost" onClick={onClose}>
            {t("common.close")}
          </Button>
          {canAiEdit && (
            <Button
              type="button"
              disabled={start.isPending || instruction.trim().length < 2}
              onClick={() =>
                start.mutate(
                  {
                    job: "page_edit",
                    payload: { page_id: page.id, instruction: instruction.trim() },
                  },
                  {
                    onSuccess: () => {
                      toast.success(t("coloring.pages.editQueued"))
                      onClose()
                    },
                  },
                )
              }
            >
              {kt("applyChange")}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function buildPuzzleBookPages(
  book: PuzzleBook,
  singleSided: boolean,
  includeSolutions: boolean,
): ReactNode[] {
  const out: ReactNode[] = []
  for (const page of book.pages) {
    if (singleSided) {
      out.push(
        <div
          key={`blank-${page.id}`}
          className="flex h-full items-center justify-center p-6 text-center"
        >
          <span className="max-w-[22ch] text-[11px] text-[#9b9387]">
            Verso em branco (ideal para recorte ou preenchimento)
          </span>
        </div>,
      )
    }
    out.push(
      <div key={page.id} className="flex h-full flex-col items-center justify-between gap-2">
        <div className="flex min-h-0 w-full flex-1 items-center justify-center overflow-hidden">
          {page.puzzle_revision_id ? (
            <img
              src={revisionUrl(page.puzzle_revision_id)}
              alt={page.title || `Página ${page.index}`}
              draggable={false}
              className="pointer-events-none max-h-full max-w-full object-contain"
            />
          ) : (
            <span className="text-muted-foreground text-xs">Página ainda não gerada</span>
          )}
        </div>
        {page.title && (
          <p className="w-full truncate text-center font-serif text-[#6e6559] text-xs">
            {page.index}. {page.title}
          </p>
        )}
      </div>,
    )
  }
  const solutions = includeSolutions ? book.pages.filter((p) => p.solution_revision_id) : []
  if (solutions.length > 0) {
    out.push(
      <div
        key="answer-key-divider"
        className="flex h-full flex-col items-center justify-center gap-2 text-center"
      >
        <p className="font-serif text-2xl text-[#221e19]">Gabarito</p>
        <p className="text-[#6e6559] text-xs">{solutions.length} soluções</p>
      </div>,
    )
    for (const page of solutions) {
      if (!page.solution_revision_id) continue
      out.push(
        <div
          key={`sol-${page.id}`}
          className="flex h-full flex-col items-center justify-between gap-2"
        >
          <div className="flex min-h-0 w-full flex-1 items-center justify-center overflow-hidden">
            <img
              src={revisionUrl(page.solution_revision_id)}
              alt={`Gabarito — ${page.title || `Página ${page.index}`}`}
              draggable={false}
              className="pointer-events-none max-h-full max-w-full object-contain"
            />
          </div>
          <p className="w-full truncate text-center font-serif text-[#6e6559] text-xs">
            Gabarito · {page.index}. {page.title}
          </p>
        </div>,
      )
    }
  }
  return out
}

function ExportWork({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  const geometry = usePuzzleCoverGeometry(book.id)
  const preflight = usePuzzlePreflight(book.id)
  const saveCover = useSetPuzzleCover(book.id)
  const startJob = useStartPuzzleJob(book.id)
  const [singleSided, setSingleSided] = useState(book.kind === "papercraft")
  const hasSolutions = book.pages.some((p) => Boolean(p.solution_revision_id))
  const [includeSolutions, setIncludeSolutions] = useState(book.answer_key && hasSolutions)

  const g = geometry.data
  const donePages = book.pages.filter((p) => p.status === "done" && p.puzzle_revision_id).length
  const totalPages = book.pages.length
  const hasPages = donePages > 0
  const allPagesDone = totalPages > 0 && donePages === totalPages
  const hasCover = Boolean(book.cover.revision_id)
  const preflightErrors = preflight.data?.errors ?? []
  const preflightOk = !preflight.isPending && !preflight.isError && preflightErrors.length === 0

  const bookTitle = book.cover.title.trim() || book.title
  const coverImageUrl = book.cover.revision_id ? revisionUrl(book.cover.revision_id) : undefined
  const blurb =
    book.synopsis.trim() || `${bookTitle} — ${donePages} páginas prontas para impressão.`

  const discretePages = useMemo(
    () => buildPuzzleBookPages(book, singleSided, includeSolutions),
    [book, singleSided, includeSolutions],
  )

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

  const specs = buildGeometrySpecs(
    g,
    t,
    hasSolutions ? [{ label: "Gabarito", value: includeSolutions ? "Incluído" : "Opcional" }] : [],
  )

  const answerKeyPayload = hasSolutions ? { include_answer_key: includeSolutions } : {}

  return (
    <ExportWorkspace
      publicationId={book.id}
      jobTypes={["puzzles.export", "puzzles.cover"]}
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
          {hasSolutions && (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                size="xs"
                variant={includeSolutions ? "default" : "outline"}
                onClick={() => setIncludeSolutions((v) => !v)}
              >
                {includeSolutions ? "Gabarito no PDF: incluído" : "Gabarito no PDF: omitido"}
              </Button>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <PuzzleJobButton
              book={book}
              job="export"
              payload={{ what: "book", ...answerKeyPayload }}
              variant="default"
              disabled={!hasPages}
            >
              {t("coloring.export.preview")}
            </PuzzleJobButton>
            <PuzzleJobButton
              book={book}
              job="export"
              payload={{ what: "interior", ...answerKeyPayload }}
              disabled={!hasPages}
            >
              {t("coloring.export.interior")}
            </PuzzleJobButton>
            <PuzzleJobButton
              book={book}
              job="export"
              payload={{ what: "cover" }}
              disabled={!hasCover}
            >
              {t("coloring.export.cover")}
            </PuzzleJobButton>
          </div>
          {g?.pdfx_available && (
            <div className="flex flex-wrap gap-2">
              <PuzzleJobButton
                book={book}
                job="export"
                payload={{ what: "interior", pdfx: true, ...answerKeyPayload }}
                disabled={!hasPages}
              >
                {t("coloring.export.interiorPdfx")}
              </PuzzleJobButton>
              <PuzzleJobButton
                book={book}
                job="export"
                payload={{ what: "cover", pdfx: true }}
                disabled={!hasCover}
              >
                {t("coloring.export.coverPdfx")}
              </PuzzleJobButton>
            </div>
          )}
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
        bookKey: `${singleSided ? "single" : "double"}-${includeSolutions ? "key" : "nokey"}`,
        disabled: !hasPages && !hasCover,
        extraControls: (
          <>
            <Button
              type="button"
              size="xs"
              variant={singleSided ? "default" : "secondary"}
              onClick={() => setSingleSided((v) => !v)}
            >
              {singleSided ? "Verso em branco: ativo" : "Verso em branco: desligado"}
            </Button>
            {hasSolutions && (
              <Button
                type="button"
                size="xs"
                variant={includeSolutions ? "default" : "secondary"}
                onClick={() => setIncludeSolutions((v) => !v)}
              >
                {includeSolutions ? "Gabarito: ativo" : "Gabarito: desligado"}
              </Button>
            )}
          </>
        ),
      }}
    />
  )
}

const SECTION_KINDS = [
  "maze",
  "dot_to_dot",
  "word_search",
  "crossword",
  "sudoku",
  "cryptogram",
  "planner",
  "papercraft",
] as const

type SectionKind = (typeof SECTION_KINDS)[number]

function puzzlePagesToHtml(pages: PuzzlePage[]): string {
  if (pages.length === 0) return ""
  return pages
    .map((page) => {
      const heading = escapeHtml(page.title.trim() || `Página ${page.index}`)
      const parts = [`<h2>${heading}</h2>`]
      if (page.theme.trim()) {
        parts.push(`<blockquote><p>${escapeHtml(page.theme.trim())}</p></blockquote>`)
      }
      if (page.words.length > 0) {
        parts.push(`<ul>${page.words.map((w) => `<li>${escapeHtml(w)}</li>`).join("")}</ul>`)
      }
      return parts.join("")
    })
    .join("")
}

function htmlToPuzzlePages(html: string): PuzzleOutlineDraft[] {
  if (typeof DOMParser === "undefined") return []
  const doc = new DOMParser().parseFromString(html, "text/html")
  const nodes = Array.from(doc.body.children)
  const hasHeadings = nodes.some((el) => /^H[1-3]$/.test(el.tagName))

  if (!hasHeadings) {
    const out: PuzzleOutlineDraft[] = []
    for (const el of nodes) {
      const text = (el.textContent ?? "").trim()
      if (!text) continue
      out.push({ title: `Página ${out.length + 1}`, theme: text, words: [] })
    }
    return out
  }

  const pages: PuzzleOutlineDraft[] = []
  let current: { title: string; themes: string[]; words: string[] } | null = null

  const flush = () => {
    if (!current) return
    const theme = current.themes.join(" ").trim()
    if (!current.title && !theme && current.words.length === 0) return
    pages.push({
      title: current.title || `Página ${pages.length + 1}`,
      theme,
      words: current.words,
    })
  }

  for (const el of nodes) {
    const text = (el.textContent ?? "").trim()
    if (/^H[1-3]$/.test(el.tagName)) {
      flush()
      current = { title: text, themes: [], words: [] }
      continue
    }
    if (!text) continue
    if (!current) current = { title: `Página ${pages.length + 1}`, themes: [], words: [] }
    if (el.tagName === "BLOCKQUOTE") {
      current.themes.push(text)
    } else if (el.tagName === "UL" || el.tagName === "OL") {
      for (const li of Array.from(el.querySelectorAll("li"))) {
        const w = (li.textContent ?? "").trim()
        if (w) current.words.push(w)
      }
    } else if (current.themes.length === 0) {
      current.themes.push(text)
    } else {
      current.words.push(text)
    }
  }
  flush()
  return pages
}

function PlanPanel({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  const kinds = useKindMap()
  const addPage = useAddPuzzlePage(book.id)
  const delPage = useDeletePuzzlePage(book.id)
  const updatePage = useUpdatePuzzlePage(book.id)
  const saveOutline = useSavePuzzleOutline(book.id)
  const addSection = useAddPuzzleSection(book.id)
  const delSection = useDeletePuzzleSection(book.id)
  const ai = useAiBusy(book.id)
  const outlineBusy = ai.isBusy("outline")
  const [mode, setMode] = useState<OutlineViewMode>("editor")
  const [newSecKind, setNewSecKind] = useState<SectionKind>("maze")
  const [newSecTitle, setNewSecTitle] = useState("")
  const generated = book.pages.some((p) => p.puzzle_revision_id)
  const initialHtml = useMemo(() => puzzlePagesToHtml(book.pages), [book.pages])
  const countItems = useCallback((html: string) => htmlToPuzzlePages(html).length, [])

  const sectionItems = SECTION_KINDS.map((k) => ({
    value: k,
    label: kinds[k]?.label ?? k,
  }))

  return (
    <div className="flex flex-col gap-8">
      <HubDetail id="sections" title={t("puzzles.sections.title")}>
        <Card tone="surface" size="sm">
          <CardContent className="flex flex-col gap-4 pt-2">
            <div className="flex flex-wrap gap-2">
              {book.sections.map((sec) => (
                <div
                  key={sec.id}
                  className="inline-flex items-center gap-2 rounded-full border bg-mint-soft/50 px-3 py-1.5 text-xs"
                >
                  <span className="font-medium text-ink">{sec.title}</span>
                  <Badge variant="outline" className="text-[10px]">
                    {kinds[sec.kind]?.label ?? sec.kind}
                  </Badge>
                  {book.sections.length > 1 && (
                    <button
                      type="button"
                      onClick={() => delSection.mutate(sec.id)}
                      className="text-ink-muted hover:text-destructive"
                      aria-label={t("common.delete")}
                    >
                      ×
                    </button>
                  )}
                </div>
              ))}
            </div>
            <div className="flex flex-wrap items-end gap-2 border-t pt-3">
              <div className="w-44">
                <Select
                  value={newSecKind}
                  items={sectionItems}
                  onValueChange={(v) => setNewSecKind((v as SectionKind) ?? "maze")}
                >
                  <SelectTrigger className="w-full">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {sectionItems.map((item) => (
                      <SelectItem key={item.value} value={item.value}>
                        {item.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <Input
                value={newSecTitle}
                onChange={(e) => setNewSecTitle(e.target.value)}
                placeholder={t("puzzles.sections.namePlaceholder")}
                className="max-w-xs"
              />
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={addSection.isPending}
                onClick={() => {
                  const title = newSecTitle.trim() || kinds[newSecKind]?.label || newSecKind
                  addSection.mutate(
                    { kind: newSecKind, title },
                    { onSuccess: () => setNewSecTitle("") },
                  )
                }}
              >
                <HugeiconsIcon icon={Add01Icon} size={15} strokeWidth={2} aria-hidden />
                {t("puzzles.sections.add")}
              </Button>
            </div>
          </CardContent>
        </Card>
      </HubDetail>

      <HubDetail id="outline-list" title={t("puzzles.outline.listTitle")}>
        <div className="flex flex-col gap-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <OutlineModeToggle mode={mode} onChange={setMode} />

            <div className="flex flex-wrap items-center gap-2">
              <PuzzleJobButton
                book={book}
                job="outline"
                payload={{ use_llm: true }}
                variant="outline"
                disabled={!book.briefing_ready || generated}
                busy={outlineBusy}
              >
                <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
                {book.pages.length > 0
                  ? t("coloring.outline.rewriteAi")
                  : t("coloring.outline.writeAi")}
              </PuzzleJobButton>
              <PuzzleJobButton
                book={book}
                job="outline"
                payload={{ use_llm: false }}
                variant="ghost"
                disabled={generated}
              >
                {t("puzzles.outline.buildOffline")}
              </PuzzleJobButton>
              {mode === "cards" && (
                <Button
                  size="sm"
                  variant="outline"
                  disabled={addPage.isPending}
                  onClick={() => addPage.mutate({})}
                >
                  {t("coloring.outline.addPage")}
                </Button>
              )}
            </div>
          </div>

          {!book.briefing_ready && (
            <p className="text-muted-foreground text-sm">{t("coloring.outline.needBriefing")}</p>
          )}

          {mode === "editor" ? (
            <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
              <RichScriptEditor
                initialHtml={initialHtml}
                countItems={countItems}
                countLabel={(count) => t("common.pages", { count })}
                saving={saveOutline.isPending}
                quoteLabel={t("puzzles.fields.theme")}
                onSave={async (html) => {
                  const next = htmlToPuzzlePages(html)
                  await saveOutline.mutateAsync({ existing: book.pages, next })
                  toast.success(t("coloring.outline.saved", { count: next.length }))
                }}
              />
            </AiBusyRegion>
          ) : book.pages.length === 0 && outlineBusy ? (
            <AiBusyImage className="h-48 border" label={ai.label("outline")} />
          ) : (
            <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
              <div id="script" className="grid scroll-mt-24 gap-4 xl:grid-cols-2">
                {book.pages.map((page) => (
                  <OutlineRow
                    key={page.id}
                    page={page}
                    kindLabel={kinds[page.kind]?.label ?? page.kind}
                    onSave={(body) =>
                      updatePage.mutate(
                        { pageId: page.id, body },
                        { onSuccess: () => toast.success(t("common.saved")) },
                      )
                    }
                    onDelete={() => delPage.mutate(page.id)}
                  />
                ))}
              </div>
            </AiBusyRegion>
          )}
        </div>
      </HubDetail>
    </div>
  )
}

function OutlineRow({
  page,
  kindLabel,
  onSave,
  onDelete,
}: {
  page: PuzzlePage
  kindLabel: string
  onSave: (body: { title: string; theme: string; words: string[] }) => void
  onDelete: () => void
}) {
  const { t } = useTranslation()
  const [title, setTitle] = useState(page.title)
  const [theme, setTheme] = useState(page.theme)
  const [wordsText, setWordsText] = useState(page.words.join("\n"))
  const hasWords = page.kind === "word_search" || page.kind === "crossword"

  return (
    <Card tone="surface" size="sm">
      <CardHeader>
        <CardTitle className="text-base">
          {t("coloring.outline.page", { index: page.index })}
        </CardTitle>
        <CardDescription className="text-xs">{kindLabel}</CardDescription>
        <CardAction>
          <Badge variant="outline">{t(`coloring.status.${page.status}`)}</Badge>
        </CardAction>
      </CardHeader>
      <CardContent>
        <FieldGroup>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field>
              <FieldLabel>{t("coloring.outline.pageTitle")}</FieldLabel>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel>{t("puzzles.fields.theme")}</FieldLabel>
              <Input value={theme} onChange={(e) => setTheme(e.target.value)} />
            </Field>
          </div>
          {hasWords && (
            <Field>
              <FieldLabel>{t("puzzles.fields.words")}</FieldLabel>
              <Textarea rows={4} value={wordsText} onChange={(e) => setWordsText(e.target.value)} />
            </Field>
          )}
        </FieldGroup>
      </CardContent>
      <CardFooter className="justify-between gap-2">
        <Button
          size="xs"
          onClick={() =>
            onSave({
              title,
              theme,
              words: hasWords
                ? wordsText
                    .split(/\r?\n/)
                    .map((w) => w.trim())
                    .filter(Boolean)
                : [],
            })
          }
        >
          {t("common.save")}
        </Button>
        <Button size="xs" variant="ghost" onClick={onDelete}>
          <HugeiconsIcon icon={Delete02Icon} size={14} strokeWidth={1.9} aria-hidden />
          {t("common.delete")}
        </Button>
      </CardFooter>
    </Card>
  )
}

function PuzzlePageInspector({ book, page }: { book: PuzzleBook; page: PuzzlePage }) {
  const { t } = useTranslation()
  const update = useUpdatePuzzlePage(book.id)
  const [seed, setSeed] = useState(String(page.seed))
  const [wordsText, setWordsText] = useState(page.words.join("\n"))

  const cwEntries =
    page.kind === "crossword" && page.payload
      ? ((page.payload as { entries?: CrosswordEntry[] }).entries ?? [])
      : []
  const [clues, setClues] = useState<Record<string, string>>(() =>
    Object.fromEntries(cwEntries.map((e) => [e.id, e.clue])),
  )

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="text-muted-foreground">
          {page.theme} · seed {page.seed}
        </span>
        <Badge variant={page.validation_issues.length ? "destructive" : "secondary"}>
          {page.validation_issues.length
            ? t("puzzles.review.issuesCount", { count: page.validation_issues.length })
            : t("puzzles.review.valid")}
        </Badge>
      </div>
      <PuzzleGridPreview kind={page.kind} page={page} />

      {page.validation_issues.length > 0 && (
        <div className="rounded-lg border border-destructive/30 bg-err-bg p-3 text-err text-xs">
          <ul className="list-disc pl-4">
            {page.validation_issues.map((issue) => (
              <li key={issue}>{issue}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4 border-t pt-4 md:grid-cols-2">
        <Field>
          <FieldLabel>{t("puzzles.fields.seed")}</FieldLabel>
          <div className="flex gap-2">
            <Input inputMode="numeric" value={seed} onChange={(e) => setSeed(e.target.value)} />
            <Button
              type="button"
              variant="outline"
              disabled={update.isPending}
              onClick={() => {
                const nextSeed = Number(seed) || page.seed + 1
                setSeed(String(nextSeed))
                update.mutate(
                  { pageId: page.id, body: { seed: nextSeed, regenerate: true } },
                  { onSuccess: () => toast.success(t("puzzles.pages.regenerated")) },
                )
              }}
            >
              {t("puzzles.pages.applySeed")}
            </Button>
          </div>
        </Field>

        {page.kind === "word_search" && (
          <Field>
            <FieldLabel>{t("puzzles.fields.words")}</FieldLabel>
            <Textarea rows={4} value={wordsText} onChange={(e) => setWordsText(e.target.value)} />
            <Button
              type="button"
              size="sm"
              className="mt-2 w-fit"
              disabled={update.isPending}
              onClick={() =>
                update.mutate(
                  {
                    pageId: page.id,
                    body: {
                      words: wordsText
                        .split(/\r?\n/)
                        .map((w) => w.trim())
                        .filter(Boolean),
                      regenerate: true,
                    },
                  },
                  { onSuccess: () => toast.success(t("puzzles.pages.regenerated")) },
                )
              }
            >
              {t("puzzles.pages.updateWords")}
            </Button>
          </Field>
        )}
      </div>

      {page.kind === "crossword" && cwEntries.length > 0 && (
        <div className="flex flex-col gap-3 border-t pt-4">
          <h3 className="font-heading text-base font-semibold">{t("puzzles.fields.clues")}</h3>
          <div className="grid gap-3 md:grid-cols-2">
            {cwEntries.map((entry) => (
              <Field key={entry.id}>
                <FieldLabel className="font-mono text-xs">
                  {entry.answer} ({entry.direction === "across" ? "→" : "↓"})
                </FieldLabel>
                <Input
                  maxLength={36}
                  value={clues[entry.id] ?? entry.clue}
                  onChange={(e) => setClues((prev) => ({ ...prev, [entry.id]: e.target.value }))}
                />
              </Field>
            ))}
          </div>
          <Button
            type="button"
            size="sm"
            className="w-fit"
            disabled={update.isPending}
            onClick={() =>
              update.mutate(
                { pageId: page.id, body: { clues } },
                { onSuccess: () => toast.success(t("common.saved")) },
              )
            }
          >
            {t("puzzles.pages.saveClues")}
          </Button>
        </div>
      )}
    </div>
  )
}
