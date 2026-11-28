import { SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, type ReactNode, useCallback, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useNavigate, useOutletContext } from "react-router"
import { toast } from "sonner"

import { AiBusyImage, AiBusyRegion } from "~/components/ai-busy"
import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "~/components/ui/card"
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
import { Spinner } from "~/components/ui/spinner"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
import { StatusBadge } from "~/features/coloring/components"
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
import { Hub, HubCard, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobs } from "~/features/jobs/queries"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { ProseBook, ProseChapter } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import {
  type ProseJob,
  type ProseOutlineDraft,
  useAddProseChapter,
  useDeleteProseChapter,
  useProseBook,
  useProseCast,
  useProseCoverGeometry,
  useProsePreflight,
  useSaveProseOutline,
  useSetProseBible,
  useSetProseCover,
  useStartProseJob,
  useUpdateProseChapter,
} from "./queries"

export type ProseStageKey = "identity" | "pages" | "export"
const STAGES: readonly ProseStageKey[] = ["identity", "pages", "export"]

export function isProseStage(stage: string): stage is ProseStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

type GuideKey = "bible" | "cast" | "outline"
type EditTarget = { chapter: ProseChapter; instruction: string }

/** Prose book stage, following the coloring flow: guide → chapters (edit + AI review) → export. */
export function ProseStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: ProseStageKey
}) {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = useProseBook(publicationId)
  const startProse = useStartProseJob(publicationId)
  const kt = useKindText("prose", book.data?.kind ?? "")
  const [guideOpen, setGuideOpen] = useState(false)
  const [edit, setEdit] = useState<EditTarget | null>(null)
  const [lastStage, setLastStage] = useState<ProseStageKey>(stage)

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
                title={t("guide.title")}
                subtitle={kt(book.data.with_cast ? "lede" : "ledeNoCast")}
                onBack={() => setGuideOpen(false)}
                actions={<GenerateButton book={book.data} />}
              />
              <ProseGuide
                book={book.data}
                onExit={() => setGuideOpen(false)}
                onEdit={(chapter) => setEdit({ chapter, instruction: "" })}
              />
            </div>
          ) : stage === "identity" ? (
            <div className="flex flex-col gap-8">
              <InlineJobStatus publicationId={book.data.id} />
              <Hub
                title={kt("hubTitle")}
                lede={kt("hubLede")}
                next={t("coloring.hub.nextMove")}
                motionKey="prose-identity"
              >
                <GuideHubCard
                  steps={proseGuideSteps(book.data, kt)}
                  photo={PHOTOS.sketchbook}
                  title={t("guide.title")}
                  onOpen={() => setGuideOpen(true)}
                />
                {guideState(proseGuideSteps(book.data, kt)).complete ? (
                  <HubCard
                    tone="deep"
                    title={t("coloring.autopilot.title")}
                    status={
                      <span className="inline-flex items-center rounded-full border border-current/25 px-2.5 py-0.5 text-xs tabular">
                        {book.data.chapters.length
                          ? t("guide.autopilotProgressChapters", {
                              done: book.data.chapters.filter((c) => c.body.trim()).length,
                              total: book.data.chapters.length,
                            })
                          : t("coloring.autopilot.idle")}
                      </span>
                    }
                    actions={
                      <Button
                        size="sm"
                        variant="default"
                        disabled={book.data.chapters.length === 0 || startProse.isPending}
                        onClick={() => {
                          const empty = book.data.chapters.filter((c) => !c.body.trim())
                          const targets = empty.length > 0 ? empty : book.data.chapters
                          for (const ch of targets) {
                            startProse.mutate({ job: "chapter", payload: { chapter_id: ch.id } })
                          }
                          void navigate(`/p/${book.data.id}/pages`)
                        }}
                      >
                        {t("coloring.autopilot.full")}
                      </Button>
                    }
                  >
                    {t("guide.autopilotHintChapters")}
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
                <ChaptersWork book={book.data} onEdit={setEdit} />
              ) : (
                <ExportWork book={book.data} />
              )}
              {footerNav}
            </div>
          )}
          {edit && (
            <ChapterDialog
              key={edit.chapter.id}
              book={book.data}
              chapter={book.data.chapters.find((c) => c.id === edit.chapter.id) ?? edit.chapter}
              initialInstruction={edit.instruction}
              onClose={() => setEdit(null)}
            />
          )}
        </>
      )}
    </QueryState>
  )
}

/** The guide pages of a prose book, shared by the hub card and the wizard. */
function proseGuideSteps(book: ProseBook, kt: KindText): GuideStep<GuideKey>[] {
  const bible = Boolean(book.bible)
  const cast = !book.with_cast || book.characters.length > 0
  const outline = book.chapters.length > 0
  const step = (key: GuideKey, done: boolean, unlocked: boolean, extra?: string) => ({
    key,
    done,
    unlocked,
    extra,
    title: kt(`steps.${key}.title`),
    hint: kt(`steps.${key}.hint`),
    doneWhen: kt(`steps.${key}.doneWhen`),
  })
  const steps: GuideStep<GuideKey>[] = [step("bible", bible, true)]
  if (book.with_cast) {
    steps.push(
      step(
        "cast",
        cast,
        bible,
        book.characters.length ? kt("castCount", { count: book.characters.length }) : undefined,
      ),
    )
  }
  steps.push(
    step(
      "outline",
      outline,
      outline || (bible && cast),
      outline ? kt("chapters", { count: book.chapters.length }) : undefined,
    ),
  )
  return steps
}

function JobButton({
  book,
  job,
  payload,
  children,
  variant = "outline",
  size = "sm",
  disabled,
  busy,
}: {
  book: ProseBook
  job: ProseJob
  payload?: Record<string, unknown>
  children: ReactNode
  variant?: "default" | "outline" | "ghost"
  size?: "xs" | "sm" | "default"
  disabled?: boolean
  /** The AI is already producing what this button asks for. */
  busy?: boolean
}) {
  const start = useStartProseJob(book.id)
  const working = busy || start.isPending
  return (
    <Button
      variant={variant}
      size={size}
      disabled={disabled || working}
      aria-busy={working || undefined}
      onClick={() => start.mutate({ job, payload })}
    >
      {working && <Spinner className="size-3.5" aria-hidden />}
      {children}
    </Button>
  )
}

function GenerateButton({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const { complete, done } = guideState(proseGuideSteps(book, kt))
  const hasText = book.chapters.some((c) => c.body.trim())
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex" />}>
        <JobButton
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
        </JobButton>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">
        {!book.briefing_ready
          ? t("guide.needBriefing")
          : complete && hasText
            ? kt("generateHintText")
            : kt("generateHint")}
      </TooltipContent>
    </Tooltip>
  )
}

function ProseGuide({
  book,
  onExit,
  onEdit,
}: {
  book: ProseBook
  onExit: () => void
  onEdit: (chapter: ProseChapter) => void
}) {
  const kt = useKindText("prose", book.kind)
  const setBible = useSetProseBible(book.id)
  const ai = useAiBusy(book.id)
  return (
    <GuideWizard
      steps={proseGuideSteps(book, kt)}
      onExit={onExit}
      status={
        <InlineJobStatus
          publicationId={book.id}
          types={["prose.concept", "prose.bible", "prose.outline"]}
        />
      }
      render={(key) => {
        switch (key) {
          case "bible":
            return (
              <AiBusyRegion busy={ai.isBusy("bible")} label={ai.label("bible")}>
                <BiblePanel
                  bible={book.bible as Bible | null}
                  saving={setBible.isPending}
                  onSave={(bible) => setBible.mutate(bible)}
                  labels={{
                    rules: kt("rules"),
                    beats: kt("beats"),
                    beatPages: kt("beatChapters"),
                    showMoral: book.with_cast,
                  }}
                />
              </AiBusyRegion>
            )
          case "cast":
            return <CastPanel book={book} />
          case "outline":
            return <OutlinePanel book={book} onEdit={onEdit} />
        }
      }}
    />
  )
}

function CastPanel({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const cast = useProseCast(book.id)
  const ai = useAiBusy(book.id)
  const castBusy = ai.isBusy("cast")
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) return
    cast.mutate(
      { kind: "add", name: name.trim(), description: description.trim() },
      {
        onSuccess: () => {
          setName("")
          setDescription("")
        },
      },
    )
  }
  return (
    <div className="flex flex-col gap-5">
      {book.bible && (
        <div className="flex justify-end">
          <JobButton
            book={book}
            job="concept"
            payload={{ redo: false, outline: false }}
            busy={castBusy}
          >
            {kt("castFromGuide")}
          </JobButton>
        </div>
      )}
      {book.characters.length === 0 ? (
        castBusy ? (
          <AiBusyImage className="h-40 border" label={ai.label("cast")} />
        ) : (
          <p className="text-muted-foreground text-sm">{t("coloring.cast.empty")}</p>
        )
      ) : (
        <AiBusyRegion busy={castBusy} label={ai.label("cast")}>
          <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {book.characters.map((c) => (
              <li key={c.id}>
                <CharacterCard book={book} character={c} />
              </li>
            ))}
          </ul>
        </AiBusyRegion>
      )}
      <form onSubmit={submit} className="border-t pt-4">
        <FieldGroup>
          <div className="grid gap-4 md:grid-cols-[16rem_minmax(0,1fr)_auto] md:items-end">
            <Field>
              <FieldLabel htmlFor="prose-char-name">{t("coloring.cast.name")}</FieldLabel>
              <Input id="prose-char-name" value={name} onChange={(e) => setName(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel htmlFor="prose-char-desc">{t("coloring.cast.description")}</FieldLabel>
              <Input
                id="prose-char-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </Field>
            <Button type="submit" disabled={cast.isPending || !name.trim()}>
              {t("coloring.cast.add")}
            </Button>
          </div>
        </FieldGroup>
      </form>
    </div>
  )
}

function CharacterCard({
  book,
  character,
}: {
  book: ProseBook
  character: ProseBook["characters"][number]
}) {
  const { t } = useTranslation()
  const cast = useProseCast(book.id)
  const [description, setDescription] = useState(character.description)
  const dirty = description.trim() !== character.description
  return (
    <div className="flex h-full flex-col gap-3 border p-4">
      <span className="font-semibold">{character.name}</span>
      <Textarea
        value={description}
        rows={4}
        onChange={(e) => setDescription(e.target.value)}
        aria-label={t("coloring.cast.description")}
      />
      <div className="mt-auto flex flex-wrap gap-2">
        {dirty && (
          <Button
            size="xs"
            onClick={() => cast.mutate({ kind: "patch", characterId: character.id, description })}
          >
            {t("common.save")}
          </Button>
        )}
        <Button
          size="xs"
          variant="ghost"
          onClick={() => cast.mutate({ kind: "delete", characterId: character.id })}
        >
          {t("common.delete")}
        </Button>
      </div>
    </div>
  )
}

function proseChaptersToHtml(chapters: ProseChapter[]): string {
  if (chapters.length === 0) return ""
  return chapters
    .map((ch) => {
      const heading = escapeHtml(ch.title.trim() || `Capítulo ${ch.index}`)
      const parts = [`<h2>${heading}</h2>`]
      const lines = ch.summary
        .split(/\n+/)
        .map((line) => line.trim())
        .filter(Boolean)
      for (const line of lines) {
        parts.push(`<p>${escapeHtml(line)}</p>`)
      }
      return parts.join("")
    })
    .join("")
}

function htmlToProseChapters(html: string): ProseOutlineDraft[] {
  if (typeof DOMParser === "undefined") return []
  const doc = new DOMParser().parseFromString(html, "text/html")
  const nodes = Array.from(doc.body.children)
  const hasHeadings = nodes.some((el) => /^H[1-3]$/.test(el.tagName))

  if (!hasHeadings) {
    const out: ProseOutlineDraft[] = []
    for (const el of nodes) {
      const text = (el.textContent ?? "").trim()
      if (!text) continue
      out.push({ title: `Capítulo ${out.length + 1}`, summary: text })
    }
    return out
  }

  const chapters: ProseOutlineDraft[] = []
  let current: { title: string; lines: string[] } | null = null

  const flush = () => {
    if (!current) return
    const summary = current.lines.join("\n").trim()
    if (!current.title && !summary) return
    chapters.push({ title: current.title || `Capítulo ${chapters.length + 1}`, summary })
  }

  for (const el of nodes) {
    const text = (el.textContent ?? "").trim()
    if (/^H[1-3]$/.test(el.tagName)) {
      flush()
      current = { title: text, lines: [] }
      continue
    }
    if (!text) continue
    if (!current) current = { title: `Capítulo ${chapters.length + 1}`, lines: [] }
    if (el.tagName === "UL" || el.tagName === "OL") {
      const items = Array.from(el.querySelectorAll("li"))
        .map((li) => (li.textContent ?? "").trim())
        .filter(Boolean)
      if (items.length > 0) current.lines.push(items.join("; "))
    } else {
      current.lines.push(text)
    }
  }
  flush()
  return chapters
}

function OutlinePanel({
  book,
  onEdit,
}: {
  book: ProseBook
  onEdit: (chapter: ProseChapter) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const add = useAddProseChapter(book.id)
  const saveOutline = useSaveProseOutline(book.id)
  const ai = useAiBusy(book.id)
  const outlineBusy = ai.isBusy("outline")
  const hasText = book.chapters.some((c) => c.body.trim())
  const [mode, setMode] = useState<OutlineViewMode>("editor")
  const initialHtml = useMemo(() => proseChaptersToHtml(book.chapters), [book.chapters])
  const countItems = useCallback((html: string) => htmlToProseChapters(html).length, [])

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <OutlineModeToggle mode={mode} onChange={setMode} />

        <div className="flex flex-wrap items-center gap-2">
          <JobButton
            book={book}
            job="outline"
            payload={{ use_llm: true }}
            variant="outline"
            disabled={!book.briefing_ready || hasText}
            busy={outlineBusy}
          >
            <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
            {book.chapters.length > 0
              ? t("coloring.outline.rewriteAi")
              : t("coloring.outline.writeAi")}
          </JobButton>
          {mode === "cards" && (
            <Button
              size="sm"
              variant="outline"
              disabled={add.isPending}
              onClick={() => add.mutate({})}
            >
              {t("prose.outline.addChapter")}
            </Button>
          )}
        </div>
      </div>

      {!book.briefing_ready && (
        <p className="text-muted-foreground text-sm">{t("coloring.outline.needBriefing")}</p>
      )}
      {hasText && <p className="text-muted-foreground text-xs">{kt("outlineLocked")}</p>}

      {mode === "editor" ? (
        <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
          <RichScriptEditor
            initialHtml={initialHtml}
            countItems={countItems}
            countLabel={(count) => kt("chapters", { count })}
            saving={saveOutline.isPending}
            insertLabel={t("prose.outline.addChapter")}
            insertHeadingPrefix="Capítulo"
            onSave={async (html) => {
              const next = htmlToProseChapters(html)
              await saveOutline.mutateAsync({ existing: book.chapters, next })
              toast.success(t("coloring.outline.saved", { count: next.length }))
            }}
          />
        </AiBusyRegion>
      ) : book.chapters.length === 0 && outlineBusy ? (
        <AiBusyImage className="h-48 border" label={ai.label("outline")} />
      ) : (
        <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
          <ol id="script" className="grid scroll-mt-24 gap-4 xl:grid-cols-2">
            {book.chapters.map((ch) => (
              <li key={ch.id}>
                <ProseOutlineCard book={book} chapter={ch} onEdit={onEdit} />
              </li>
            ))}
          </ol>
        </AiBusyRegion>
      )}
    </div>
  )
}

function ProseOutlineCard({
  book,
  chapter,
  onEdit,
}: {
  book: ProseBook
  chapter: ProseChapter
  onEdit: (chapter: ProseChapter) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const update = useUpdateProseChapter(book.id)
  const remove = useDeleteProseChapter(book.id)
  const [title, setTitle] = useState(chapter.title)
  const [summary, setSummary] = useState(chapter.summary)
  const dirty = title !== chapter.title || summary !== chapter.summary
  return (
    <Card size="sm" className="h-full">
      <CardHeader>
        <CardTitle>{kt("chapterN", { index: chapter.index })}</CardTitle>
        <CardAction>
          <StatusBadge status={chapter.status} />
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <Field>
          <FieldLabel htmlFor={`pt-${chapter.id}`}>{t("coloring.outline.pageTitle")}</FieldLabel>
          <Input id={`pt-${chapter.id}`} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <Field>
          <FieldLabel htmlFor={`ps-${chapter.id}`}>{t("prose.fields.summary")}</FieldLabel>
          <Textarea
            id={`ps-${chapter.id}`}
            value={summary}
            rows={4}
            onChange={(e) => setSummary(e.target.value)}
          />
        </Field>
        <div className="mt-auto flex flex-wrap gap-2">
          <Button
            size="xs"
            disabled={!dirty || update.isPending}
            onClick={() => update.mutate({ chapterId: chapter.id, body: { title, summary } })}
          >
            {t("common.save")}
          </Button>
          <Button size="xs" variant="outline" onClick={() => onEdit(chapter)}>
            {t("coloring.pages.script")}
          </Button>
          <Button size="xs" variant="ghost" onClick={() => remove.mutate(chapter.id)}>
            {t("common.delete")}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

function ChaptersWork({ book, onEdit }: { book: ProseBook; onEdit: (target: EditTarget) => void }) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const ai = useAiBusy(book.id)
  const { data: jobs } = useJobs(book.id)
  const start = useStartProseJob(book.id)
  const problemsOf = useReviewProblems({
    consistency: kt("review.consistency"),
    language: kt("review.language"),
    structure: kt("review.structure"),
  })
  const reviewActive = (jobs ?? []).some(
    (j) => j.type === "prose.review" && !TERMINAL.has(j.status),
  )
  const written = book.chapters.filter((c) => c.body.trim())
  const empty = book.chapters.filter((c) => !c.body.trim())
  const reviewed = written.filter((c) => c.review)
  const flagged = reviewed.filter((c) => !(c.review as AiReview).ok)

  const writeEmpty = () => {
    for (const ch of empty) start.mutate({ job: "chapter", payload: { chapter_id: ch.id } })
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline" className="tabular">
            {written.length}/{book.chapters.length}
          </Badge>
          <span className="text-muted-foreground text-sm">
            {t("prose.review.body", {
              words: book.review.total_words,
              done: written.length,
              total: book.chapters.length,
            })}
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {book.chapters.length === 0 ? (
            <Link
              to={`/p/${book.id}/identity`}
              className={buttonVariants({ variant: "default", size: "sm" })}
            >
              {t("guide.goGuide")}
              <Arrow />
            </Link>
          ) : (
            <>
              {empty.length > 0 && (
                <Button size="sm" disabled={start.isPending} onClick={writeEmpty}>
                  <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
                  {kt("writeEmpty", { count: empty.length })}
                </Button>
              )}
              {written.length > 0 && (
                <JobButton
                  book={book}
                  job="review"
                  variant={empty.length === 0 && reviewed.length === 0 ? "default" : "outline"}
                  busy={reviewActive}
                >
                  {reviewed.length > 0
                    ? t("coloring.review.recheck")
                    : t("coloring.review.startReview")}
                </JobButton>
              )}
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
        types={["prose.chapter", "prose.chapter_edit", "prose.review"]}
      />

      {!reviewActive && (
        <ReviewSummary
          reviewed={reviewed.length}
          flagged={flagged.length}
          unreviewed={written.length - reviewed.length}
          okText={kt("review.ok")}
        />
      )}

      {book.review.issues.length > 0 && (
        <ul className="ml-4 list-disc text-muted-foreground text-xs">
          {book.review.issues.map((issue) => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      )}

      <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {book.chapters.map((ch) => {
          const problems = problemsOf(ch.review as AiReview | null)
          const review = ch.review as AiReview | null
          const passed = Boolean(review?.ok)
          const target = `chapter:${ch.id}`
          const busy = ai.isBusy(target) || ch.status === "generating"
          return (
            <li
              key={ch.id}
              className={cn(
                "flex h-full flex-col gap-2 border p-4 transition-colors",
                busy && "border-mint-deep",
                problems.length > 0 && "border-destructive/60 bg-destructive/5",
                passed && "border-mint-deep bg-mint-soft/25",
              )}
            >
              <div className="flex items-center justify-between gap-2 text-sm">
                <span className="truncate font-semibold">
                  {ch.index}. {ch.title}
                </span>
                {busy ? (
                  <Badge variant="secondary" className="gap-1.5">
                    <Spinner className="size-3" aria-hidden />
                    {t("coloring.status.generating")}
                  </Badge>
                ) : (
                  <ReviewBadge
                    passed={passed}
                    problems={problems.length}
                    fallback={<StatusBadge status={ch.status} />}
                  />
                )}
              </div>
              <p className="text-muted-foreground text-xs">
                {t("prose.fields.wordsCount", { count: ch.word_count })}
              </p>
              {busy && !ch.body.trim() ? (
                <AiBusyImage className="h-28 border" label={ai.label(target)} />
              ) : (
                <AiBusyRegion busy={busy} label={ai.label(target)}>
                  {ch.summary && <p className="line-clamp-2 text-ink-soft text-xs">{ch.summary}</p>}
                  {ch.body && (
                    <p className="line-clamp-4 font-serif text-muted-foreground text-sm">
                      {ch.body}
                    </p>
                  )}
                </AiBusyRegion>
              )}
              {problems.length > 0 && (
                <div className="flex flex-col gap-2 rounded-md border border-destructive/30 bg-surface p-2.5 text-xs">
                  <ul className="ml-4 list-disc text-destructive">
                    {problems.map((p) => (
                      <li key={p}>{p}</li>
                    ))}
                  </ul>
                  {review && !review.error && (
                    <Button
                      size="xs"
                      variant="outline"
                      className="w-fit"
                      onClick={() => onEdit({ chapter: ch, instruction: problems.join("\n") })}
                    >
                      {kt("fixWithAi")}
                    </Button>
                  )}
                </div>
              )}
              <div className="mt-auto flex flex-wrap gap-2 pt-1">
                <Button size="xs" onClick={() => onEdit({ chapter: ch, instruction: "" })}>
                  {t("coloring.pages.script")}
                </Button>
                <JobButton
                  book={book}
                  job="chapter"
                  payload={{ chapter_id: ch.id }}
                  size="xs"
                  busy={busy}
                >
                  {ch.body.trim() ? kt("rewrite") : t("prose.pages.draftWithAi")}
                </JobButton>
                {ch.body.trim() && (
                  <JobButton
                    book={book}
                    job="review"
                    payload={{ chapter_ids: [ch.id] }}
                    size="xs"
                    variant="ghost"
                  >
                    {kt("reviewChapter")}
                  </JobButton>
                )}
              </div>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function ChapterDialog({
  book,
  chapter,
  initialInstruction,
  onClose,
}: {
  book: ProseBook
  chapter: ProseChapter
  initialInstruction: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("prose", book.kind)
  const update = useUpdateProseChapter(book.id)
  const start = useStartProseJob(book.id)
  const [title, setTitle] = useState(chapter.title)
  const [summary, setSummary] = useState(chapter.summary)
  const [body, setBody] = useState(chapter.body)
  const [instruction, setInstruction] = useState(initialInstruction)
  const hasText = Boolean(chapter.body.trim())
  const busy = update.isPending || start.isPending
  const dirty =
    title.trim() !== chapter.title.trim() ||
    summary.trim() !== chapter.summary.trim() ||
    body !== chapter.body

  const save = () =>
    dirty
      ? update.mutateAsync({ chapterId: chapter.id, body: { title, summary, body } })
      : Promise.resolve()

  const run = (action: "save" | "apply" | "draft") => {
    void save()
      .then(() => {
        if (action === "apply") {
          return start.mutateAsync({
            job: "chapter_edit",
            payload: { chapter_id: chapter.id, instruction: instruction.trim() },
          })
        }
        if (action === "draft") {
          return start.mutateAsync({ job: "chapter", payload: { chapter_id: chapter.id } })
        }
        return undefined
      })
      .then(() => {
        toast.success(action === "save" ? t("common.saved") : t("puzzles.jobQueued"))
        onClose()
      })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-4xl">
        <DialogHeader>
          <DialogTitle>{kt("chapterN", { index: chapter.index })}</DialogTitle>
          <DialogDescription>{kt("dialogHint")}</DialogDescription>
        </DialogHeader>
        <FieldGroup>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field>
              <FieldLabel htmlFor="ch-title">{t("coloring.outline.pageTitle")}</FieldLabel>
              <Input id="ch-title" value={title} onChange={(e) => setTitle(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel htmlFor="ch-summary">{t("prose.fields.summary")}</FieldLabel>
              <Textarea
                id="ch-summary"
                rows={2}
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
              />
            </Field>
          </div>
          <Field>
            <FieldLabel htmlFor="ch-body">{kt("body")}</FieldLabel>
            <Textarea
              id="ch-body"
              rows={16}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder={t("prose.fields.bodyPlaceholder")}
              className="font-serif text-base leading-relaxed"
            />
          </Field>
          {hasText && (
            <Field className="border-t pt-4">
              <FieldLabel htmlFor="ch-change">{t("coloring.pages.changeLabel")}</FieldLabel>
              <Textarea
                id="ch-change"
                rows={3}
                value={instruction}
                placeholder={kt("changePlaceholder")}
                onChange={(e) => setInstruction(e.target.value)}
              />
              <FieldDescription>{kt("changeHint")}</FieldDescription>
            </Field>
          )}
        </FieldGroup>
        <DialogFooter>
          <Button type="button" variant="ghost" onClick={onClose}>
            {t("common.cancel")}
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={busy || !dirty}
            onClick={() => run("save")}
          >
            {t("common.save")}
          </Button>
          {hasText ? (
            <Button
              type="button"
              disabled={busy || instruction.trim().length < 2}
              onClick={() => run("apply")}
            >
              {kt("applyToText")}
            </Button>
          ) : (
            <Button type="button" disabled={busy} onClick={() => run("draft")}>
              {kt("saveAndDraft")}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function buildProseBookContent(book: ProseBook): ReactNode {
  return (
    <>
      {book.chapters.map((chapter) => {
        const seen = new Map<string, number>()
        const paragraphs = chapter.body
          .split(/\n+/)
          .map((line) => line.trim())
          .filter(Boolean)
          .map((text) => {
            const count = (seen.get(text) ?? 0) + 1
            seen.set(text, count)
            return { key: `${chapter.id}-${text.slice(0, 32)}-${count}`, text }
          })
        return (
          <div key={chapter.id} className="mb-6">
            <h2 className="mt-6 mb-3 font-serif font-semibold text-xl text-[#221e19] leading-7 [break-after:avoid] first:mt-0">
              {chapter.index}. {chapter.title}
            </h2>
            {paragraphs.length > 0 ? (
              paragraphs.map((paragraph) => (
                <p key={paragraph.key} className="mt-3 first:mt-0">
                  {paragraph.text}
                </p>
              ))
            ) : (
              <p className="mt-3 italic text-[#6e6559] text-sm">
                {chapter.summary || "Capítulo ainda sem texto."}
              </p>
            )}
          </div>
        )
      })}
    </>
  )
}

function ExportWork({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  const geometry = useProseCoverGeometry(book.id)
  const preflight = useProsePreflight(book.id)
  const saveCover = useSetProseCover(book.id)
  const startJob = useStartProseJob(book.id)

  const g = geometry.data
  const writtenCount = book.chapters.filter((c) => c.body.trim()).length
  const totalChapters = book.chapters.length
  const ready = totalChapters > 0
  const allWritten = totalChapters > 0 && writtenCount === totalChapters
  const hasCover = Boolean(book.cover.revision_id)
  const preflightErrors = preflight.data?.errors ?? []
  const preflightOk = !preflight.isPending && !preflight.isError && preflightErrors.length === 0

  const bookTitle = book.cover.title.trim() || book.title
  const coverImageUrl = book.cover.revision_id ? revisionUrl(book.cover.revision_id) : undefined
  const blurb =
    book.synopsis.trim() ||
    `${bookTitle} — ${writtenCount} capítulos · ${book.review.total_words} palavras prontas para publicação.`
  const bookContent = useMemo(() => buildProseBookContent(book), [book])

  const checklist = [
    {
      id: "chapters",
      ok: allWritten,
      label: `Capítulos escritos (${writtenCount}/${totalChapters})`,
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
    { label: "Palavras", value: book.review.total_words.toLocaleString("pt-BR") },
  ])

  return (
    <ExportWorkspace
      publicationId={book.id}
      jobTypes={["prose.export", "prose.cover"]}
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
            <JobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "book" }}
              variant="default"
              disabled={!ready}
            >
              {t("coloring.export.preview")}
            </JobButton>
            <JobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "interior" }}
              disabled={!ready}
            >
              {t("coloring.export.interior")}
            </JobButton>
            <JobButton
              book={book}
              job="export"
              payload={{ channel: "pdf", what: "cover" }}
              disabled={!hasCover}
            >
              {t("coloring.export.cover")}
            </JobButton>
          </div>
          {g?.pdfx_available && (
            <div className="flex flex-wrap gap-2">
              <JobButton
                book={book}
                job="export"
                payload={{ channel: "pdf", what: "interior", pdfx: true }}
                disabled={!ready}
              >
                {t("coloring.export.interiorPdfx")}
              </JobButton>
              <JobButton
                book={book}
                job="export"
                payload={{ channel: "pdf", what: "cover", pdfx: true }}
                disabled={!hasCover}
              >
                {t("coloring.export.coverPdfx")}
              </JobButton>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <JobButton
              book={book}
              job="export"
              payload={{ channel: "epub_reflow" }}
              disabled={!ready}
            >
              {t("prose.export.epubAction")}
            </JobButton>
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
        disabled: !ready && !hasCover,
        children: bookContent,
      }}
    />
  )
}
