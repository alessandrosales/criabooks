import {
  Add01Icon,
  CheckmarkCircle01Icon,
  Delete02Icon,
  Download01Icon,
  Layers01Icon,
  SparklesIcon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useOutletContext } from "react-router"
import { toast } from "sonner"

import { ZoomableImage } from "~/components/image-lightbox"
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
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { revisionUrl } from "~/lib/api/client"
import type { ComicBook, ComicPage } from "~/lib/api/types"
import {
  useAddComicCharacter,
  useAddComicPage,
  useComicBook,
  useDeleteComicCharacter,
  useDeleteComicPage,
  useStartComicJob,
  useUpdateComicPage,
} from "./queries"

export type ComicStageKey = "identity" | "outline" | "pages" | "cover" | "review" | "export"

const STAGES: readonly ComicStageKey[] = [
  "identity",
  "outline",
  "pages",
  "cover",
  "review",
  "export",
]

export function isComicStage(stage: string): stage is ComicStageKey {
  return (STAGES as readonly string[]).includes(stage)
}

interface BalloonItem {
  text: string
  style: "speech" | "shout" | "narration"
}

interface PanelItem {
  keyId: string
  prompt: string
  sfx: string
  balloons: BalloonItem[]
}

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
  const [view, setView] = useState<"hub" | "work">("hub")
  const [lastStage, setLastStage] = useState<ComicStageKey>(stage)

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
              title={t(`comics.hub.${stage}.title`)}
              subtitle={t(`comics.hub.${stage}.lede`)}
              onBack={() => setView("hub")}
            />
            {stage === "identity" && <IdentityWork book={book.data} />}
            {stage === "outline" && <OutlineWork book={book.data} />}
            {stage === "pages" && <PagesWork book={book.data} />}
            {stage === "review" && <ReviewWork book={book.data} />}
            {stage === "export" && <ExportWork book={book.data} />}
          </div>
        ) : (
          <div className="flex flex-col gap-10">
            <ComicHub stage={stage} book={book.data} onOpenWork={() => setView("work")} />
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

function ComicHub({
  stage,
  book,
  onOpenWork,
}: {
  stage: ComicStageKey
  book: ComicBook
  onOpenWork: () => void
}) {
  const { t } = useTranslation()
  const startJob = useStartComicJob(book.id)
  const p = (s: string) => `/p/${book.id}/${s}`
  const done = book.pages.filter((x) => x.status === "done").length
  const pending = book.pages.length - done

  const run = (
    job: "script" | "anchor" | "sheet" | "page" | "pages" | "export",
    payload: Record<string, unknown> = {},
  ) => {
    startJob.mutate({ job, payload }, { onSuccess: () => toast.success(t("puzzles.jobQueued")) })
  }

  return (
    <Hub
      title={t(`comics.hub.${stage}.title`)}
      lede={t(`comics.hub.${stage}.lede`)}
      motionKey={`comic-${stage}`}
    >
      {stage === "identity" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.sketchbook}
            title={
              book.anchor_revision_id
                ? t("coloring.hub.identity.readyTitle")
                : t("coloring.hub.identity.anchorTitle")
            }
            actions={
              <>
                <Button disabled={startJob.isPending} onClick={() => run("anchor")}>
                  <HugeiconsIcon icon={SparklesIcon} size={16} strokeWidth={1.9} aria-hidden />
                  {book.anchor_revision_id
                    ? t("coloring.anchor.regenerate")
                    : t("coloring.anchor.generate")}
                </Button>
                <Button variant="outline" onClick={onOpenWork}>
                  {t("coloring.hub.manageCast")}
                </Button>
              </>
            }
          >
            {t("comics.identity.body", {
              direction: book.reading_direction.toUpperCase(),
              cast: book.characters.length,
            })}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("coloring.cast.title")}
            status={<Badge variant="outline">{book.characters.length}</Badge>}
            actions={
              <Button variant="outline" size="sm" onClick={onOpenWork}>
                {t("workspace.openWork")}
              </Button>
            }
          >
            {t("coloring.cast.hint")}
          </HubCard>
        </>
      )}

      {stage === "outline" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.shavings}
            title={
              book.pages.length
                ? t("coloring.hub.outline.readyTitle", { count: book.pages.length })
                : t("coloring.hub.outline.writeTitle")
            }
            actions={
              <>
                <Button
                  disabled={!book.briefing_ready || startJob.isPending}
                  onClick={() => run("script", { use_llm: true })}
                >
                  <HugeiconsIcon icon={SparklesIcon} size={16} strokeWidth={1.9} aria-hidden />
                  {book.pages.length ? t("coloring.outline.rewrite") : t("coloring.outline.write")}
                </Button>
                <Button variant="outline" onClick={onOpenWork}>
                  {t("workspace.openWork")}
                </Button>
              </>
            }
          >
            {t("comics.outline.body")}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("comics.outline.offlineTitle")}
            actions={
              <Button
                variant="outline"
                size="sm"
                disabled={startJob.isPending}
                onClick={() => run("script", { use_llm: false })}
              >
                {t("comics.outline.buildTemplate")}
              </Button>
            }
          >
            {t("comics.outline.offlineBody")}
          </HubCard>
        </>
      )}

      {stage === "pages" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.shavings}
            title={
              pending > 0 || book.pages.length === 0
                ? t("comics.pages.pendingTitle", { count: pending || 1 })
                : t("coloring.hub.pages.doneTitle")
            }
            actions={
              <>
                <Button
                  disabled={startJob.isPending}
                  onClick={() => run("pages", { only_pending: true, use_ai: true })}
                >
                  <HugeiconsIcon icon={Layers01Icon} size={16} strokeWidth={1.9} aria-hidden />
                  {t("comics.pages.composeAll")}
                </Button>
                <Button variant="outline" onClick={onOpenWork}>
                  {t("workspace.openWork")}
                </Button>
              </>
            }
          >
            {t("coloring.pages.summary", { done, total: book.pages.length })}
          </HubCard>
          <HubCard
            tone="cream"
            title={t("comics.pages.storyboardTitle")}
            actions={
              <Button
                variant="outline"
                size="sm"
                disabled={startJob.isPending}
                onClick={() => run("pages", { only_pending: false, use_ai: false })}
              >
                {t("comics.pages.composeStoryboard")}
              </Button>
            }
          >
            {t("comics.pages.storyboardBody")}
          </HubCard>
        </>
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
          {t("comics.cover.body")}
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
          {t("comics.review.body", {
            direction: book.reading_direction.toUpperCase(),
            ready: book.review.ready_pages,
            total: book.review.total_pages,
          })}
        </HubCard>
      )}

      {stage === "export" && (
        <>
          <HubCard
            featured
            tone="mint"
            photo={PHOTOS.printStudio}
            title={
              book.kind === "webtoon"
                ? t("comics.export.webtoonTitle")
                : t("comics.export.epubTitle")
            }
            actions={
              <>
                <Button
                  disabled={done === 0 || startJob.isPending}
                  onClick={() =>
                    run("export", {
                      channel: book.kind === "webtoon" ? "webtoon_strip" : "epub_fxl",
                    })
                  }
                >
                  <HugeiconsIcon icon={Download01Icon} size={16} strokeWidth={1.9} aria-hidden />
                  {book.kind === "webtoon"
                    ? t("comics.export.webtoonAction")
                    : t("comics.export.epubAction")}
                </Button>
                <Button
                  variant="outline"
                  disabled={done === 0 || startJob.isPending}
                  onClick={() => run("export", { channel: "pdf" })}
                >
                  {t("comics.export.pdfAction")}
                </Button>
              </>
            }
          >
            {book.kind === "webtoon" ? t("comics.export.webtoonBody") : t("comics.export.epubBody")}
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

function IdentityWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const addChar = useAddComicCharacter(book.id)
  const delChar = useDeleteComicCharacter(book.id)
  const startJob = useStartComicJob(book.id)
  const [name, setName] = useState("")
  const [desc, setDesc] = useState("")

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card tone="surface" size="sm">
        <CardHeader>
          <CardTitle>{t("coloring.anchor.title")}</CardTitle>
          <CardDescription>{t("coloring.anchor.hint")}</CardDescription>
        </CardHeader>
        <CardContent>
          {book.anchor_revision_id ? (
            <ZoomableImage
              src={revisionUrl(book.anchor_revision_id)}
              alt={t("coloring.anchor.title")}
              buttonClassName="max-w-sm"
              className="aspect-square w-full rounded-lg border object-cover"
            />
          ) : (
            <p className="text-muted-foreground text-sm">{t("coloring.anchor.empty")}</p>
          )}
        </CardContent>
      </Card>

      <Card tone="surface" size="sm">
        <CardHeader>
          <CardTitle>{t("coloring.cast.title")}</CardTitle>
          <CardDescription>{t("coloring.cast.hint")}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            {book.characters.map((c) => (
              <div
                key={c.id}
                className="flex items-center justify-between gap-2 rounded-lg border p-3"
              >
                <div className="min-w-0">
                  <p className="font-medium text-sm">{c.name}</p>
                  {c.description && (
                    <p className="truncate text-muted-foreground text-xs">{c.description}</p>
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <Button
                    size="xs"
                    variant="outline"
                    onClick={() =>
                      startJob.mutate({ job: "sheet", payload: { character_id: c.id } })
                    }
                  >
                    {c.sheet_revision_id
                      ? t("coloring.cast.redoSheet")
                      : t("coloring.cast.makeSheet")}
                  </Button>
                  <Button size="xs" variant="ghost" onClick={() => delChar.mutate(c.id)}>
                    <HugeiconsIcon icon={Delete02Icon} size={14} strokeWidth={1.9} aria-hidden />
                  </Button>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-col gap-2 border-t pt-3">
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t("coloring.cast.name")}
            />
            <Input
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              placeholder={t("coloring.cast.description")}
            />
            <Button
              size="sm"
              className="w-fit"
              disabled={!name.trim() || addChar.isPending}
              onClick={() =>
                addChar.mutate(
                  { name: name.trim(), description: desc.trim() },
                  {
                    onSuccess: () => {
                      setName("")
                      setDesc("")
                    },
                  },
                )
              }
            >
              <HugeiconsIcon icon={Add01Icon} size={15} strokeWidth={2} aria-hidden />
              {t("coloring.cast.add")}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function OutlineWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const addPage = useAddComicPage(book.id)
  const delPage = useDeleteComicPage(book.id)
  const updatePage = useUpdateComicPage(book.id)

  return (
    <HubDetail id="comic-outline" title={t("coloring.outline.title")}>
      <div className="flex flex-col gap-4">
        <div className="flex justify-end">
          <Button size="sm" variant="outline" onClick={() => addPage.mutate({})}>
            <HugeiconsIcon icon={Add01Icon} size={15} strokeWidth={2} aria-hidden />
            {t("coloring.outline.addPage")}
          </Button>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {book.pages.map((page) => (
            <ComicPageEditorCard
              key={page.id}
              page={page}
              layouts={book.available_layouts}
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
      </div>
    </HubDetail>
  )
}

function ComicPageEditorCard({
  page,
  layouts,
  onSave,
  onDelete,
}: {
  page: ComicPage
  layouts: string[]
  onSave: (body: {
    title: string
    layout: string
    panels: Record<string, unknown>[]
    compose: boolean
  }) => void
  onDelete: () => void
}) {
  const { t } = useTranslation()
  const [title, setTitle] = useState(page.title)
  const [layout, setLayout] = useState(page.layout)
  const [panels, setPanels] = useState<PanelItem[]>(() =>
    (page.panels ?? []).map((raw, i) => {
      const p = raw as Partial<PanelItem>
      return {
        keyId: `${page.id}-panel-${i + 1}`,
        prompt: String(p.prompt ?? ""),
        sfx: String(p.sfx ?? ""),
        balloons: Array.isArray(p.balloons) ? p.balloons : [],
      }
    }),
  )

  const layoutItems = layouts.map((l) => ({ value: l, label: l }))

  const updatePanel = (idx: number, patch: Partial<PanelItem>) => {
    setPanels((prev) => prev.map((item, i) => (i === idx ? { ...item, ...patch } : item)))
  }

  return (
    <Card tone="surface" size="sm">
      <CardHeader>
        <CardTitle className="text-base">
          {t("coloring.outline.page", { index: page.index })}
        </CardTitle>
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
              <FieldLabel>{t("comics.fields.layout")}</FieldLabel>
              <Select
                value={layout}
                items={layoutItems}
                onValueChange={(v) => setLayout(String(v ?? "dramatic_4"))}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {layoutItems.map((item) => (
                    <SelectItem key={item.value} value={item.value}>
                      {item.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </Field>
          </div>
          {panels.map((panel, idx) => (
            <div key={panel.keyId} className="flex flex-col gap-2 rounded-lg border p-3">
              <span className="font-medium text-xs text-ink-muted">
                {t("comics.fields.panel", { index: idx + 1 })}
              </span>
              <Textarea
                rows={2}
                value={panel.prompt}
                placeholder={t("comics.fields.promptPlaceholder")}
                onChange={(e) => updatePanel(idx, { prompt: e.target.value })}
              />
              <div className="grid gap-2 sm:grid-cols-2">
                <Input
                  value={panel.balloons[0]?.text ?? ""}
                  placeholder={t("comics.fields.balloonPlaceholder")}
                  onChange={(e) =>
                    updatePanel(idx, {
                      balloons: e.target.value
                        ? [{ text: e.target.value, style: panel.balloons[0]?.style ?? "speech" }]
                        : [],
                    })
                  }
                />
                <Input
                  value={panel.sfx}
                  placeholder="SFX (ex.: BOOM, WHOOSH)"
                  onChange={(e) => updatePanel(idx, { sfx: e.target.value })}
                />
              </div>
            </div>
          ))}
        </FieldGroup>
      </CardContent>
      <CardFooter className="justify-between gap-2">
        <div className="flex gap-1.5">
          <Button
            size="xs"
            onClick={() =>
              onSave({
                title,
                layout,
                panels: panels as unknown as Record<string, unknown>[],
                compose: true,
              })
            }
          >
            {t("comics.outline.saveAndCompose")}
          </Button>
        </div>
        <Button size="xs" variant="ghost" onClick={onDelete}>
          <HugeiconsIcon icon={Delete02Icon} size={14} strokeWidth={1.9} aria-hidden />
          {t("common.delete")}
        </Button>
      </CardFooter>
    </Card>
  )
}

function PagesWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const startJob = useStartComicJob(book.id)
  return (
    <HubDetail id="comic-pages" title={t("coloring.pages.title")}>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {book.pages.map((p) => (
          <Card key={p.id} tone="surface" size="sm">
            <CardHeader>
              <CardTitle className="text-base">{p.title}</CardTitle>
              <CardDescription className="text-xs">
                {p.layout} · {book.reading_direction.toUpperCase()}
              </CardDescription>
              <CardAction>
                <Badge variant="outline">{t(`coloring.status.${p.status}`)}</Badge>
              </CardAction>
            </CardHeader>
            <CardContent>
              {p.art_revision_id ? (
                <ZoomableImage
                  src={revisionUrl(p.art_revision_id)}
                  alt={p.title}
                  className="w-full rounded-md border object-contain"
                />
              ) : (
                <div className="rounded-md border border-dashed p-8 text-center text-muted-foreground text-xs">
                  {t("coloring.pages.noArt")}
                </div>
              )}
            </CardContent>
            <CardFooter className="gap-2">
              <Button
                size="xs"
                variant="outline"
                onClick={() =>
                  startJob.mutate({ job: "page", payload: { page_id: p.id, use_ai: false } })
                }
              >
                {t("comics.pages.composeStoryboard")}
              </Button>
              <Button
                size="xs"
                onClick={() =>
                  startJob.mutate({ job: "page", payload: { page_id: p.id, use_ai: true } })
                }
              >
                {t("coloring.pages.generate")}
              </Button>
            </CardFooter>
          </Card>
        ))}
      </div>
    </HubDetail>
  )
}

function ReviewWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  return (
    <Card tone="surface" size="sm">
      <CardHeader>
        <CardTitle>{t("comics.review.title")}</CardTitle>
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
          {t("comics.review.body", {
            direction: book.reading_direction.toUpperCase(),
            ready: book.review.ready_pages,
            total: book.review.total_pages,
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

function ExportWork({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  return (
    <HubDetail id="comic-exports" title={t("coloring.export.history")}>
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
