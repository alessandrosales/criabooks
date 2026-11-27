import {
  Add01Icon,
  CheckmarkCircle01Icon,
  Delete02Icon,
  Download01Icon,
  GridViewIcon,
  SparklesIcon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useOutletContext } from "react-router"
import { toast } from "sonner"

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
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { Textarea } from "~/components/ui/textarea"
import { Hub, HubCard, HubDetail, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { useKindMap } from "~/features/kinds/queries"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { PuzzleBook, PuzzlePage } from "~/lib/api/types"
import { type CrosswordEntry, PuzzleGridPreview } from "./PuzzleGridPreview"
import {
  useAddPuzzlePage,
  useAddPuzzleSection,
  useDeletePuzzlePage,
  useDeletePuzzleSection,
  usePuzzleBook,
  useStartPuzzleJob,
  useUpdatePuzzlePage,
} from "./queries"

export type PuzzleStageKey = "outline" | "pages" | "cover" | "review" | "export"

const STAGES: readonly PuzzleStageKey[] = ["outline", "pages", "cover", "review", "export"]

export function isPuzzleStage(stage: string): stage is PuzzleStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

export function PuzzleStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: PuzzleStageKey
}) {
  const { t } = useTranslation()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = usePuzzleBook(publicationId)
  const [view, setView] = useState<"hub" | "work">("hub")
  const [lastStage, setLastStage] = useState<PuzzleStageKey>(stage)

  if (stage !== lastStage) {
    setLastStage(stage)
    setView("hub")
  }

  const prevStage = stages[stageIndex - 1]
  const nextStage = stages[stageIndex + 1]

  return (
    <QueryState isPending={book.isPending} error={book.error} onRetry={() => void book.refetch()}>
      {book.data &&
        (view === "work" && stage !== "cover" ? (
          <div className="flex flex-col gap-6">
            <StepBackBar
              title={t(`puzzles.hub.${stage}.title`)}
              subtitle={t(`puzzles.hub.${stage}.lede`)}
              onBack={() => setView("hub")}
            />
            {stage === "outline" && <OutlineWork book={book.data} />}
            {stage === "pages" && <PagesWork book={book.data} />}
            {stage === "review" && <ReviewWork book={book.data} />}
            {stage === "export" && <ExportWork book={book.data} />}
          </div>
        ) : (
          <div className="flex flex-col gap-10">
            <PuzzleHub stage={stage} book={book.data} onOpenWork={() => setView("work")} />
            <StepFooterNav
              prev={
                prevStage
                  ? {
                      to: `/p/${publicationId}/${prevStage}`,
                      label: t(`stages.${prevStage}`),
                    }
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
          </div>
        ))}
    </QueryState>
  )
}

function PuzzleHub({
  stage,
  book,
  onOpenWork,
}: {
  stage: PuzzleStageKey
  book: PuzzleBook
  onOpenWork: () => void
}) {
  const { t } = useTranslation()
  const startJob = useStartPuzzleJob(book.id)
  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.filter((p) => p.status !== "done").length
  const issueCount = book.pages.reduce((acc, p) => acc + p.validation_issues.length, 0)
  const photo = book.kind === "word_search" ? PHOTOS.letterpress : PHOTOS.typecase
  const p = (s: string) => `/p/${book.id}/${s}`

  const run = (job: "outline" | "generate" | "export", payload: Record<string, unknown> = {}) => {
    startJob.mutate({ job, payload }, { onSuccess: () => toast.success(t("puzzles.jobQueued")) })
  }

  return (
    <Hub
      title={t(`puzzles.hub.${stage}.title`)}
      lede={t(`puzzles.hub.${stage}.lede`)}
      next={t("coloring.hub.nextMove")}
      motionKey={`puzzle-${stage}`}
    >
      {stage === "outline" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={photo}
            title={
              book.pages.length
                ? t("puzzles.hub.outline.readyTitle", { count: book.pages.length })
                : t("puzzles.hub.outline.emptyTitle")
            }
            actions={
              <>
                <Button
                  disabled={!book.briefing_ready || startJob.isPending}
                  onClick={() => run("outline", { use_llm: true })}
                >
                  <HugeiconsIcon icon={SparklesIcon} size={16} strokeWidth={1.9} aria-hidden />
                  {book.pages.length ? t("puzzles.outline.rebuild") : t("puzzles.outline.build")}
                </Button>
                {book.pages.length > 0 && (
                  <Link to={p("pages")} className={buttonVariants({ variant: "outline" })}>
                    {t("coloring.hub.goPages")}
                    <Arrow />
                  </Link>
                )}
              </>
            }
          >
            {book.briefing_ready
              ? t("puzzles.hub.outline.body", { count: book.puzzle_count })
              : t("coloring.outline.needBriefing")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("puzzles.outline.offlineTitle")}
            actions={
              <>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={!book.briefing_ready || startJob.isPending}
                  onClick={() => run("outline", { use_llm: false })}
                >
                  {t("puzzles.outline.buildOffline")}
                </Button>
                <Button variant="outline" size="sm" onClick={onOpenWork}>
                  {t("workspace.openWork")}
                </Button>
              </>
            }
          >
            {t("puzzles.outline.offlineBody")}
          </HubCard>
        </>
      )}

      {stage === "pages" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={photo}
            title={
              pending > 0 || book.pages.length === 0
                ? t("puzzles.hub.pages.pendingTitle", {
                    count: book.pages.length ? pending : book.puzzle_count,
                  })
                : t("puzzles.hub.pages.doneTitle")
            }
            actions={
              <>
                <Button
                  disabled={!book.briefing_ready || startJob.isPending}
                  onClick={() => run("generate", { only_pending: true, use_llm_clues: true })}
                >
                  <HugeiconsIcon icon={GridViewIcon} size={16} strokeWidth={1.9} aria-hidden />
                  {t("puzzles.pages.generateAll")}
                </Button>
                {done > 0 && (
                  <Link to={p("review")} className={buttonVariants({ variant: "outline" })}>
                    {t("coloring.hub.goReview")}
                    <Arrow />
                  </Link>
                )}
              </>
            }
          >
            {t("puzzles.pages.summary", { done, total: book.pages.length })}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("puzzles.pages.regenerateAllTitle")}
            actions={
              <>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={book.pages.length === 0 || startJob.isPending}
                  onClick={() => run("generate", { only_pending: false, use_llm_clues: false })}
                >
                  {t("puzzles.pages.regenerateAll")}
                </Button>
                <Button variant="outline" size="sm" onClick={onOpenWork}>
                  {t("workspace.openWork")}
                </Button>
              </>
            }
          >
            {t("puzzles.pages.regenerateAllBody")}
          </HubCard>
        </>
      )}

      {stage === "cover" && (
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.printStudio}
          title={t("puzzles.hub.cover.cardTitle")}
          actions={
            <Link to={p("review")} className={buttonVariants()}>
              {t("coloring.hub.goReview")}
              <Arrow />
            </Link>
          }
        >
          {t("puzzles.hub.cover.cardBody")}
        </HubCard>
      )}

      {stage === "review" && (
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.printStudio}
          title={
            issueCount === 0 && done === book.pages.length && done > 0
              ? t("puzzles.hub.review.readyTitle")
              : t("puzzles.hub.review.pendingTitle", { count: issueCount + pending })
          }
          actions={
            <>
              <Button variant="outline" onClick={onOpenWork}>
                {t("workspace.openWork")}
              </Button>
              <Link to={p("export")} className={buttonVariants()}>
                {t("coloring.hub.goExport")}
                <Arrow />
              </Link>
            </>
          }
        >
          {t("puzzles.hub.review.body", { done, total: book.pages.length, issues: issueCount })}
        </HubCard>
      )}

      {stage === "export" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.printStudio}
            title={t("puzzles.hub.export.cardTitle")}
            actions={
              <Button
                disabled={done === 0 || startJob.isPending}
                onClick={() => run("export", { include_answer_key: true })}
              >
                <HugeiconsIcon icon={Download01Icon} size={16} strokeWidth={1.9} aria-hidden />
                {t("puzzles.export.withKey")}
              </Button>
            }
          >
            {t("puzzles.hub.export.cardBody")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("puzzles.export.withoutKeyTitle")}
            actions={
              <>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={done === 0 || startJob.isPending}
                  onClick={() => run("export", { include_answer_key: false })}
                >
                  {t("puzzles.export.withoutKey")}
                </Button>
                <Button variant="outline" size="sm" onClick={onOpenWork}>
                  {t("coloring.export.history")}
                </Button>
              </>
            }
          >
            {t("puzzles.export.withoutKeyBody")}
          </HubCard>
        </>
      )}
    </Hub>
  )
}

const SECTION_KINDS = [
  "maze",
  "dot_to_dot",
  "word_search",
  "crossword",
  "sudoku",
  "cryptogram",
] as const

type SectionKind = (typeof SECTION_KINDS)[number]

function OutlineWork({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  const kinds = useKindMap()
  const addPage = useAddPuzzlePage(book.id)
  const delPage = useDeletePuzzlePage(book.id)
  const updatePage = useUpdatePuzzlePage(book.id)
  const addSection = useAddPuzzleSection(book.id)
  const delSection = useDeletePuzzleSection(book.id)
  const [newSecKind, setNewSecKind] = useState<SectionKind>("maze")
  const [newSecTitle, setNewSecTitle] = useState("")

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
        <div className="flex flex-col gap-4">
          <div className="flex justify-end">
            <Button
              size="sm"
              variant="outline"
              disabled={addPage.isPending}
              onClick={() => addPage.mutate({})}
            >
              <HugeiconsIcon icon={Add01Icon} size={15} strokeWidth={2} aria-hidden />
              {t("puzzles.outline.addPage")}
            </Button>
          </div>
          {book.pages.length === 0 ? (
            <Card tone="surface">
              <CardContent className="py-8 text-center text-muted-foreground text-sm">
                {t("puzzles.outline.empty")}
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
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

function PagesWork({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  const [selectedId, setSelectedId] = useState<string>(book.pages[0]?.id ?? "")
  const selected = book.pages.find((p) => p.id === selectedId) ?? book.pages[0]

  if (!selected) {
    return (
      <Card tone="surface">
        <CardContent className="py-8 text-center text-muted-foreground text-sm">
          {t("puzzles.outline.empty")}
        </CardContent>
      </Card>
    )
  }

  return (
    <HubDetail id="puzzle-editor" title={t("puzzles.pages.editorTitle")}>
      <div className="grid gap-6 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <Card tone="surface" size="sm" className="h-fit">
          <CardHeader>
            <CardTitle className="text-base">{t("puzzles.pages.list")}</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-1.5">
            {book.pages.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setSelectedId(p.id)}
                className={`flex items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition-colors ${
                  p.id === selected.id
                    ? "bg-mint text-deep font-medium"
                    : "hover:bg-muted text-ink-soft"
                }`}
              >
                <span className="truncate">
                  {p.index}. {p.theme || p.title}
                </span>
                <Badge variant="outline" className="ml-2 shrink-0 text-[10px]">
                  {t(`coloring.status.${p.status}`)}
                </Badge>
              </button>
            ))}
          </CardContent>
        </Card>

        <PuzzlePageInspector key={selected.id} book={book} page={selected} />
      </div>
    </HubDetail>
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
    <Card tone="surface">
      <CardHeader>
        <CardTitle>{page.title}</CardTitle>
        <CardDescription>
          {page.theme} · seed {page.seed}
        </CardDescription>
        <CardAction>
          <Badge variant={page.validation_issues.length ? "destructive" : "secondary"}>
            {page.validation_issues.length
              ? t("puzzles.review.issuesCount", { count: page.validation_issues.length })
              : t("puzzles.review.valid")}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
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
      </CardContent>
    </Card>
  )
}

function ReviewWork({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  return (
    <HubDetail id="puzzle-review" title={t("puzzles.review.title")}>
      <div className="grid gap-3 md:grid-cols-2">
        {book.pages.map((p) => {
          const ok = p.status === "done" && p.validation_issues.length === 0
          return (
            <Card key={p.id} tone="surface" size="sm">
              <CardHeader>
                <CardTitle className="text-base">{p.title}</CardTitle>
                <CardDescription>{p.theme}</CardDescription>
                <CardAction>
                  <Badge variant={ok ? "secondary" : "destructive"}>
                    {ok && (
                      <HugeiconsIcon
                        icon={CheckmarkCircle01Icon}
                        size={13}
                        strokeWidth={2}
                        aria-hidden
                      />
                    )}
                    {ok
                      ? t("puzzles.review.valid")
                      : t("puzzles.review.issuesCount", {
                          count: p.validation_issues.length || 1,
                        })}
                  </Badge>
                </CardAction>
              </CardHeader>
              {p.validation_issues.length > 0 && (
                <CardContent className="text-err text-xs">
                  <ul className="list-disc pl-4">
                    {p.validation_issues.map((issue) => (
                      <li key={issue}>{issue}</li>
                    ))}
                  </ul>
                </CardContent>
              )}
            </Card>
          )
        })}
      </div>
    </HubDetail>
  )
}

function ExportWork({ book }: { book: PuzzleBook }) {
  const { t } = useTranslation()
  return (
    <HubDetail id="puzzle-exports" title={t("coloring.export.history")}>
      {book.exports.length === 0 ? (
        <Card tone="surface">
          <CardContent className="py-8 text-center text-muted-foreground text-sm">
            {t("coloring.export.none")}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {book.exports.map((ex) => (
            <Card key={ex.revision_id} tone="surface" size="sm">
              <CardHeader>
                <CardTitle className="text-base">{ex.name}</CardTitle>
                <CardDescription>{(ex.byte_size / 1024).toFixed(0)} KB</CardDescription>
                <CardAction>
                  <a
                    href={revisionUrl(ex.revision_id)}
                    download={ex.name}
                    className={buttonVariants({ size: "xs" })}
                  >
                    <HugeiconsIcon icon={Download01Icon} size={14} strokeWidth={2} aria-hidden />
                    {t("coloring.export.download")}
                  </a>
                </CardAction>
              </CardHeader>
            </Card>
          ))}
        </div>
      )}
    </HubDetail>
  )
}
