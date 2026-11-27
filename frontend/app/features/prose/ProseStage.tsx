import {
  Add01Icon,
  CheckmarkCircle01Icon,
  Delete02Icon,
  Download01Icon,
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
import { Textarea } from "~/components/ui/textarea"
import { Hub, HubCard, HubDetail, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { ProseBook, ProseChapter } from "~/lib/api/types"
import {
  useAddProseChapter,
  useDeleteProseChapter,
  useProseBook,
  useStartProseJob,
  useUpdateProseChapter,
} from "./queries"

export type ProseStageKey = "outline" | "pages" | "cover" | "review" | "export"
const STAGES: readonly ProseStageKey[] = ["outline", "pages", "cover", "review", "export"]

export function isProseStage(stage: string): stage is ProseStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

export function ProseStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: ProseStageKey
}) {
  const { t } = useTranslation()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = useProseBook(publicationId)
  const [view, setView] = useState<"hub" | "work">("hub")
  const [lastStage, setLastStage] = useState<ProseStageKey>(stage)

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
              title={t(`prose.hub.${stage}.title`)}
              subtitle={t(`prose.hub.${stage}.lede`)}
              onBack={() => setView("hub")}
            />
            {stage === "outline" && <OutlineWork book={book.data} />}
            {stage === "pages" && <ManuscriptWork book={book.data} />}
            {stage === "review" && <ReviewWork book={book.data} />}
            {stage === "export" && <ExportWork book={book.data} />}
          </div>
        ) : (
          <div className="flex flex-col gap-10">
            <ProseHub stage={stage} book={book.data} onOpenWork={() => setView("work")} />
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
          </div>
        ))}
    </QueryState>
  )
}

function ProseHub({
  stage,
  book,
  onOpenWork,
}: {
  stage: ProseStageKey
  book: ProseBook
  onOpenWork: () => void
}) {
  const { t } = useTranslation()
  const startJob = useStartProseJob(book.id)
  const p = (s: string) => `/p/${book.id}/${s}`

  const run = (job: "outline" | "chapter" | "export", payload: Record<string, unknown> = {}) => {
    startJob.mutate({ job, payload }, { onSuccess: () => toast.success(t("puzzles.jobQueued")) })
  }

  return (
    <Hub
      title={t(`prose.hub.${stage}.title`)}
      lede={t(`prose.hub.${stage}.lede`)}
      motionKey={`prose-${stage}`}
    >
      {stage === "outline" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.paper}
            title={
              book.chapters.length
                ? t("prose.outline.readyTitle", { count: book.chapters.length })
                : t("prose.outline.emptyTitle")
            }
            actions={
              <>
                <Button
                  disabled={!book.briefing_ready || startJob.isPending}
                  onClick={() => run("outline", { use_llm: true })}
                >
                  <HugeiconsIcon icon={SparklesIcon} size={16} strokeWidth={1.9} aria-hidden />
                  {t("prose.outline.generate")}
                </Button>
                <Button variant="outline" onClick={onOpenWork}>
                  {t("workspace.openWork")}
                </Button>
              </>
            }
          >
            {t("prose.outline.body")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("prose.outline.offlineTitle")}
            actions={
              <Button
                variant="outline"
                size="sm"
                disabled={startJob.isPending}
                onClick={() => run("outline", { use_llm: false })}
              >
                {t("prose.outline.buildTemplate")}
              </Button>
            }
          >
            {t("prose.outline.offlineBody")}
          </HubCard>
        </>
      )}

      {stage === "pages" && (
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.paper}
          title={t("prose.pages.cardTitle", {
            done: book.review.completed_chapters,
            total: book.review.chapters,
          })}
          actions={
            <Button onClick={onOpenWork}>
              {t("workspace.openWork")}
              <Arrow />
            </Button>
          }
        >
          {t("prose.pages.cardBody", { words: book.review.total_words })}
        </HubCard>
      )}

      {stage === "cover" && (
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.letterpress}
          title={t("puzzles.hub.cover.cardTitle")}
          actions={
            <Link to={p("review")} className={buttonVariants()}>
              {t("coloring.hub.goReview")}
              <Arrow />
            </Link>
          }
        >
          {t("prose.cover.body")}
        </HubCard>
      )}

      {stage === "review" && (
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.printStudio}
          title={
            book.review.ok
              ? t("coloring.hub.review.readyTitle")
              : t("puzzles.hub.review.pendingTitle", { count: book.review.issues.length || 1 })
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
          {t("prose.review.body", {
            words: book.review.total_words,
            done: book.review.completed_chapters,
            total: book.review.chapters,
          })}
        </HubCard>
      )}

      {stage === "export" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.printStudio}
            title={t("prose.export.cardTitle")}
            actions={
              <>
                <Button
                  disabled={book.chapters.length === 0 || startJob.isPending}
                  onClick={() => run("export", { channel: "pdf" })}
                >
                  <HugeiconsIcon icon={Download01Icon} size={16} strokeWidth={1.9} aria-hidden />
                  {t("prose.export.pdfAction")}
                </Button>
                <Button
                  variant="outline"
                  disabled={book.chapters.length === 0 || startJob.isPending}
                  onClick={() => run("export", { channel: "epub_reflow" })}
                >
                  {t("prose.export.epubAction")}
                </Button>
              </>
            }
          >
            {t("prose.export.cardBody")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("coloring.export.history")}
            status={<Badge variant="outline">{book.exports.length}</Badge>}
            actions={
              <Button variant="outline" size="sm" onClick={onOpenWork}>
                {t("coloring.hub.see")}
              </Button>
            }
          >
            {t("coloring.hub.export.historyBody")}
          </HubCard>
        </>
      )}
    </Hub>
  )
}

function OutlineWork({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  const addCh = useAddProseChapter(book.id)
  const delCh = useDeleteProseChapter(book.id)
  const updCh = useUpdateProseChapter(book.id)

  return (
    <HubDetail id="prose-outline" title={t("prose.outline.listTitle")}>
      <div className="flex flex-col gap-4">
        <div className="flex justify-end">
          <Button size="sm" variant="outline" onClick={() => addCh.mutate({})}>
            <HugeiconsIcon icon={Add01Icon} size={15} strokeWidth={2} aria-hidden />
            {t("prose.outline.addChapter")}
          </Button>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {book.chapters.map((ch) => (
            <ChapterOutlineRow
              key={ch.id}
              chapter={ch}
              onSave={(body) =>
                updCh.mutate(
                  { chapterId: ch.id, body },
                  { onSuccess: () => toast.success(t("common.saved")) },
                )
              }
              onDelete={() => delCh.mutate(ch.id)}
            />
          ))}
        </div>
      </div>
    </HubDetail>
  )
}

function ChapterOutlineRow({
  chapter,
  onSave,
  onDelete,
}: {
  chapter: ProseChapter
  onSave: (body: { title: string; summary: string }) => void
  onDelete: () => void
}) {
  const { t } = useTranslation()
  const [title, setTitle] = useState(chapter.title)
  const [summary, setSummary] = useState(chapter.summary)

  return (
    <Card tone="surface" size="sm">
      <CardHeader>
        <CardTitle className="text-base">{chapter.title}</CardTitle>
        <CardDescription className="text-xs">
          {t("prose.fields.wordsCount", { count: chapter.word_count })}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <FieldGroup>
          <Field>
            <FieldLabel>{t("coloring.outline.pageTitle")}</FieldLabel>
            <Input value={title} onChange={(e) => setTitle(e.target.value)} />
          </Field>
          <Field>
            <FieldLabel>{t("prose.fields.summary")}</FieldLabel>
            <Textarea rows={3} value={summary} onChange={(e) => setSummary(e.target.value)} />
          </Field>
        </FieldGroup>
      </CardContent>
      <CardFooter className="justify-between">
        <Button size="xs" onClick={() => onSave({ title, summary })}>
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

function ManuscriptWork({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  const [selectedId, setSelectedId] = useState(book.chapters[0]?.id ?? "")
  const selected = book.chapters.find((c) => c.id === selectedId) ?? book.chapters[0]

  if (!selected) {
    return (
      <Card tone="surface">
        <CardContent className="py-8 text-center text-muted-foreground text-sm">
          {t("prose.outline.emptyTitle")}
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[16rem_minmax(0,1fr)]">
      <Card tone="surface" size="sm" className="h-fit">
        <CardHeader>
          <CardTitle className="text-base">{t("prose.outline.listTitle")}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-1.5">
          {book.chapters.map((ch) => (
            <button
              key={ch.id}
              type="button"
              onClick={() => setSelectedId(ch.id)}
              className={`flex items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition-colors ${
                ch.id === selected.id
                  ? "bg-mint text-deep font-medium"
                  : "hover:bg-muted text-ink-soft"
              }`}
            >
              <span className="truncate">{ch.title}</span>
              <span className="tabular ml-2 text-xs opacity-70">{ch.word_count}</span>
            </button>
          ))}
        </CardContent>
      </Card>
      <ChapterEditor key={selected.id} bookId={book.id} chapter={selected} />
    </div>
  )
}

function ChapterEditor({ bookId, chapter }: { bookId: string; chapter: ProseChapter }) {
  const { t } = useTranslation()
  const update = useUpdateProseChapter(bookId)
  const startJob = useStartProseJob(bookId)
  const [body, setBody] = useState(chapter.body)

  return (
    <Card tone="surface">
      <CardHeader>
        <CardTitle>{chapter.title}</CardTitle>
        {chapter.summary && <CardDescription>{chapter.summary}</CardDescription>}
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <Textarea
          rows={18}
          value={body}
          onChange={(e) => setBody(e.target.value)}
          placeholder={t("prose.fields.bodyPlaceholder")}
          className="font-serif text-base leading-relaxed"
        />
        <div className="flex flex-wrap gap-2">
          <Button
            disabled={update.isPending}
            onClick={() =>
              update.mutate(
                { chapterId: chapter.id, body: { body } },
                { onSuccess: () => toast.success(t("common.saved")) },
              )
            }
          >
            {t("common.save")}
          </Button>
          <Button
            variant="outline"
            disabled={startJob.isPending}
            onClick={() =>
              startJob.mutate(
                { job: "chapter", payload: { chapter_id: chapter.id } },
                { onSuccess: () => toast.success(t("puzzles.jobQueued")) },
              )
            }
          >
            <HugeiconsIcon icon={SparklesIcon} size={15} strokeWidth={1.9} aria-hidden />
            {t("prose.pages.draftWithAi")}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

function ReviewWork({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  return (
    <Card tone="surface" size="sm">
      <CardHeader>
        <CardTitle>{t("prose.review.title")}</CardTitle>
        <CardAction>
          <Badge variant={book.review.ok ? "secondary" : "destructive"}>
            {book.review.ok && (
              <HugeiconsIcon icon={CheckmarkCircle01Icon} size={13} strokeWidth={2} aria-hidden />
            )}
            {book.review.ok
              ? t("puzzles.review.valid")
              : t("puzzles.review.issuesCount", { count: book.review.issues.length })}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        <p>
          {t("prose.review.body", {
            words: book.review.total_words,
            done: book.review.completed_chapters,
            total: book.review.chapters,
          })}
        </p>
        {book.review.issues.length > 0 && (
          <ul className="list-disc pl-5 text-err text-xs">
            {book.review.issues.map((issue) => (
              <li key={issue}>{issue}</li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  )
}

function ExportWork({ book }: { book: ProseBook }) {
  const { t } = useTranslation()
  return (
    <HubDetail id="prose-exports" title={t("coloring.export.history")}>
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
