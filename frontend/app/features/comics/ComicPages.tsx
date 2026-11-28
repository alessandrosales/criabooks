import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"
import { toast } from "sonner"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "~/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "~/components/ui/dropdown-menu"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { Textarea } from "~/components/ui/textarea"
import { RevisionImage, StatusBadge } from "~/features/coloring/components"
import { useKindText } from "~/features/guide/kindText"
import {
  type AiReview,
  ReviewBadge,
  ReviewSummary,
  useReviewProblems,
} from "~/features/guide/review"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobs } from "~/features/jobs/queries"
import type { ComicBook, ComicPage } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { ComicJobButton } from "./ComicGuide"
import { useStartComicJob, useUpdateComicPage } from "./queries"

type BalloonStyle = "speech" | "shout" | "narration"
type Balloon = { text: string; style: BalloonStyle }
type Panel = { prompt: string; sfx: string; balloons: Balloon[]; art_revision_id?: string }

const PAGE_ASPECT: Record<string, string> = { webtoon: "aspect-[9/16]" }

export type ComicEditTarget = { page: ComicPage; instruction: string }

function useComicReviewProblems(kind: string) {
  const kt = useKindText("comics", kind)
  return useReviewProblems({
    text: kt("review.text"),
    deformation: kt("review.deformation"),
    style: kt("review.style"),
  })
}

export function ComicPagesWork({
  book,
  onEdit,
}: {
  book: ComicBook
  onEdit: (target: ComicEditTarget) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const { data: jobs } = useJobs(book.id)
  const problemsOf = useComicReviewProblems(book.kind)
  const active = (type: string) =>
    (jobs ?? []).some((j) => j.type === type && !TERMINAL.has(j.status))
  const reviewActive = active("comics.review")

  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.filter((p) => p.status === "pending" || p.status === "error").length
  const composed = book.pages.filter((p) => p.art_revision_id)
  const reviewed = composed.filter((p) => p.review)
  const flagged = reviewed.filter((p) => !(p.review as AiReview).ok)

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline" className="tabular">
            {done}/{book.pages.length}
          </Badge>
          <span className="text-muted-foreground text-sm">
            {t("coloring.pages.summary", { done, total: book.pages.length })}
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
                <ComicJobButton
                  book={book}
                  job="pages"
                  payload={{ only_pending: true, use_ai: true }}
                  variant="default"
                >
                  {t("comics.pages.composeAll")}
                </ComicJobButton>
              )}
              {done > 0 && (
                <ComicJobButton
                  book={book}
                  job="review"
                  variant={pending === 0 && reviewed.length === 0 ? "default" : "outline"}
                  disabled={reviewActive}
                >
                  {reviewed.length > 0
                    ? t("coloring.review.recheck")
                    : t("coloring.review.startReview")}
                </ComicJobButton>
              )}
              <ComicJobButton
                book={book}
                job="pages"
                payload={{ only_pending: false, use_ai: false }}
                variant="ghost"
              >
                {t("comics.pages.composeStoryboard")}
              </ComicJobButton>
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
        types={["comics.page", "comics.pages", "comics.page_edit", "comics.review"]}
      />

      {!reviewActive && (
        <ReviewSummary
          reviewed={reviewed.length}
          flagged={flagged.length}
          unreviewed={composed.length - reviewed.length}
          okText={kt("review.ok")}
          action={
            <ComicJobButton
              book={book}
              job="pages"
              size="xs"
              payload={{ page_ids: flagged.map((p) => p.id), use_ai: true }}
            >
              {t("coloring.review.redoFlagged", { count: flagged.length })}
            </ComicJobButton>
          }
        />
      )}

      {book.pages.length === 0 ? (
        <p className="text-muted-foreground text-sm">{kt("outlineEmpty")}</p>
      ) : (
        <ul
          className={cn(
            "grid gap-4",
            book.kind === "webtoon"
              ? "sm:grid-cols-2 lg:grid-cols-4 2xl:grid-cols-5"
              : "sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4",
          )}
        >
          {book.pages.map((page) => (
            <li key={page.id}>
              <PageCard
                book={book}
                page={page}
                problems={problemsOf(page.review as AiReview | null)}
                onEdit={(instruction = "") => onEdit({ page, instruction })}
              />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function PageCard({
  book,
  page,
  problems,
  onEdit,
}: {
  book: ComicBook
  page: ComicPage
  problems: string[]
  onEdit: (instruction?: string) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const start = useStartComicJob(book.id)
  const review = page.review as AiReview | null
  const passed = Boolean(review?.ok) && page.status === "done"
  const hasProblems = problems.length > 0
  const ai = useAiBusy(book.id)
  const target = `page:${page.id}`
  const busy = ai.isBusy(target) || page.status === "generating"
  return (
    <div
      className={cn(
        "flex h-full flex-col gap-2 border p-3 transition-colors",
        busy && "border-mint-deep",
        hasProblems && "border-destructive/60 bg-destructive/5",
        passed && "border-mint-deep bg-mint-soft/25",
      )}
    >
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="truncate font-semibold">
          {page.index}. {page.title || t("coloring.pages.untitled")}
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
        revisionId={page.art_revision_id}
        alt={page.title}
        className={cn("w-full border", PAGE_ASPECT[book.kind] ?? "aspect-[5/7]")}
        fallback={t("coloring.pages.noArt")}
        busy={busy}
        busyLabel={ai.label(target)}
      />
      {hasProblems && (
        <div className="flex flex-col gap-2 rounded-md border border-destructive/30 bg-surface p-2.5 text-xs">
          <ul className="ml-4 list-disc text-destructive">
            {problems.map((prob) => (
              <li key={prob}>{prob}</li>
            ))}
          </ul>
          {review && !review.error && (
            <Button
              size="xs"
              variant="outline"
              className="w-fit"
              onClick={() => onEdit(problems.join("\n"))}
            >
              {t("coloring.review.fixWithAi")}
            </Button>
          )}
        </div>
      )}
      <p className="text-muted-foreground text-xs">
        {kt("panels", { count: page.panels.length })} · {page.layout}
      </p>
      {page.error && <p className="line-clamp-3 text-destructive text-xs">{page.error}</p>}
      <div className="mt-auto flex flex-wrap gap-2">
        <Button size="xs" onClick={() => onEdit()}>
          {t("coloring.pages.script")}
        </Button>
        <Button
          size="xs"
          variant="outline"
          disabled={start.isPending}
          onClick={() => start.mutate({ job: "page", payload: { page_id: page.id, use_ai: true } })}
        >
          {page.art_revision_id ? t("coloring.pages.regenerate") : t("coloring.pages.generate")}
        </Button>
        <DropdownMenu>
          <DropdownMenuTrigger render={<Button size="xs" variant="ghost" />}>
            {t("coloring.pages.more")}
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            <DropdownMenuItem
              onClick={() =>
                start.mutate({ job: "page", payload: { page_id: page.id, use_ai: false } })
              }
            >
              {t("comics.pages.composeStoryboard")}
            </DropdownMenuItem>
            {page.art_revision_id && (
              <DropdownMenuItem
                onClick={() => start.mutate({ job: "review", payload: { page_ids: [page.id] } })}
              >
                {t("coloring.review.reviewPage")}
              </DropdownMenuItem>
            )}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  )
}

function toPanels(page: ComicPage): Panel[] {
  return (page.panels ?? []).map((raw) => {
    const p = raw as Partial<Panel>
    return {
      prompt: String(p.prompt ?? ""),
      sfx: String(p.sfx ?? ""),
      balloons: Array.isArray(p.balloons) ? p.balloons : [],
      art_revision_id: p.art_revision_id,
    }
  })
}

const ALL_PANELS = "all"

/** The page's script (grid, panels, balloons, SFX); changes can be applied to the art. */
export function ComicPageDialog({
  book,
  page,
  initialInstruction,
  onClose,
}: {
  book: ComicBook
  page: ComicPage
  initialInstruction: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const update = useUpdateComicPage(book.id)
  const start = useStartComicJob(book.id)
  const [title, setTitle] = useState(page.title)
  const [layout, setLayout] = useState(page.layout)
  const [panels, setPanels] = useState<Panel[]>(() => toPanels(page))
  const [instruction, setInstruction] = useState(initialInstruction)
  const [target, setTarget] = useState<string>(ALL_PANELS)
  const hasArt = Boolean(page.art_revision_id)
  const busy = update.isPending || start.isPending || page.status === "generating"

  const original = JSON.stringify(toPanels(page))
  const lettering = (list: Panel[]) => JSON.stringify(list.map((p) => [p.balloons, p.sfx]))
  const letteringChanged = lettering(panels) !== lettering(toPanels(page))
  /** The edit sent to the image model: the typed change, or "update the lettering". */
  const editInstruction = instruction.trim() || (letteringChanged ? kt("letteringChanged") : "")
  const dirty =
    title.trim() !== page.title.trim() ||
    layout !== page.layout ||
    JSON.stringify(panels) !== original

  const setPanel = (idx: number, patch: Partial<Panel>) =>
    setPanels((prev) => prev.map((p, i) => (i === idx ? { ...p, ...patch } : p)))

  const setBalloon = (idx: number, patch: Partial<Balloon>) => {
    const current = panels[idx].balloons[0] ?? { text: "", style: "speech" as BalloonStyle }
    const next = { ...current, ...patch }
    setPanel(idx, { balloons: next.text.trim() ? [next, ...panels[idx].balloons.slice(1)] : [] })
  }

  const layoutItems = book.available_layouts.map((l) => ({ value: l, label: l }))
  const styleItems = (["speech", "shout", "narration"] as const).map((s) => ({
    value: s,
    label: kt(`balloon.${s}`),
  }))
  const targetItems = [
    { value: ALL_PANELS, label: kt("allPanels") },
    ...panels.map((_, i) => ({
      value: String(i + 1),
      label: t("comics.fields.panel", { index: i + 1 }),
    })),
  ]

  const save = () =>
    dirty
      ? update.mutateAsync({
          pageId: page.id,
          body: { title, layout, panels: panels as unknown as Record<string, unknown>[] },
        })
      : Promise.resolve()

  const run = (action: "save" | "apply" | "compose") => {
    void save()
      .then(() => {
        if (action === "apply") {
          return start.mutateAsync({
            job: "page_edit",
            payload: {
              page_id: page.id,
              instruction: editInstruction,
              panel: target === ALL_PANELS ? null : Number(target),
            },
          })
        }
        if (action === "compose") {
          return start.mutateAsync({ job: "page", payload: { page_id: page.id, use_ai: true } })
        }
        return undefined
      })
      .then(() => {
        toast.success(
          action === "save" ? t("coloring.pages.scriptSaved") : t("coloring.pages.editQueued"),
        )
        onClose()
      })
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-5xl">
        <DialogHeader>
          <DialogTitle>
            {t("coloring.outline.page", { index: page.index })}
            {page.title ? ` · ${page.title}` : ""}
          </DialogTitle>
          <DialogDescription>
            {hasArt ? kt("scriptHint") : t("coloring.pages.scriptHintNoArt")}
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-6 md:grid-cols-[minmax(0,16rem)_minmax(0,1fr)]">
          <RevisionImage
            revisionId={page.art_revision_id}
            alt={page.title}
            className={cn("w-full border", PAGE_ASPECT[book.kind] ?? "aspect-[5/7]")}
            fallback={t("coloring.pages.noArt")}
          />
          <FieldGroup>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field>
                <FieldLabel htmlFor="comic-title">{t("coloring.outline.pageTitle")}</FieldLabel>
                <Input id="comic-title" value={title} onChange={(e) => setTitle(e.target.value)} />
              </Field>
              <Field>
                <FieldLabel>{t("comics.fields.layout")}</FieldLabel>
                <Select
                  value={layout}
                  items={layoutItems}
                  onValueChange={(v) => setLayout(String(v ?? layout))}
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
              // biome-ignore lint/suspicious/noArrayIndexKey: panels are positional
              <div key={idx} className="grid gap-2 border p-3 sm:grid-cols-[4rem_minmax(0,1fr)]">
                <RevisionImage
                  revisionId={panel.art_revision_id}
                  alt={t("comics.fields.panel", { index: idx + 1 })}
                  className="aspect-square w-16 border"
                  fallback={idx + 1}
                />
                <div className="flex flex-col gap-2">
                  <span className="font-medium text-ink-muted text-xs">
                    {t("comics.fields.panel", { index: idx + 1 })}
                  </span>
                  <Textarea
                    rows={2}
                    value={panel.prompt}
                    aria-label={t("comics.fields.promptPlaceholder")}
                    placeholder={t("comics.fields.promptPlaceholder")}
                    onChange={(e) => setPanel(idx, { prompt: e.target.value })}
                  />
                  <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_9rem_8rem]">
                    <Input
                      value={panel.balloons[0]?.text ?? ""}
                      aria-label={t("comics.fields.balloonPlaceholder")}
                      placeholder={t("comics.fields.balloonPlaceholder")}
                      onChange={(e) => setBalloon(idx, { text: e.target.value })}
                    />
                    <Select
                      value={panel.balloons[0]?.style ?? "speech"}
                      items={styleItems}
                      onValueChange={(v) =>
                        setBalloon(idx, { style: (v ?? "speech") as BalloonStyle })
                      }
                    >
                      <SelectTrigger className="w-full" aria-label={kt("balloonStyle")}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {styleItems.map((item) => (
                          <SelectItem key={item.value} value={item.value}>
                            {item.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Input
                      value={panel.sfx}
                      aria-label="SFX"
                      placeholder="SFX"
                      onChange={(e) => setPanel(idx, { sfx: e.target.value })}
                    />
                  </div>
                </div>
              </div>
            ))}
            {hasArt && (
              <Field className="border-t pt-4">
                <FieldLabel htmlFor="comic-change">{t("coloring.pages.changeLabel")}</FieldLabel>
                <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_12rem]">
                  <Textarea
                    id="comic-change"
                    rows={3}
                    value={instruction}
                    placeholder={kt("changePlaceholder")}
                    onChange={(e) => setInstruction(e.target.value)}
                  />
                  <Select
                    value={target}
                    items={targetItems}
                    onValueChange={(v) => setTarget(String(v ?? ALL_PANELS))}
                  >
                    <SelectTrigger className="w-full" aria-label={kt("changeTarget")}>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {targetItems.map((item) => (
                        <SelectItem key={item.value} value={item.value}>
                          {item.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <FieldDescription>{kt("changeHint")}</FieldDescription>
              </Field>
            )}
          </FieldGroup>
        </div>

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
            {t("coloring.outline.saveScript")}
          </Button>
          {hasArt ? (
            <>
              <Button
                type="button"
                variant="outline"
                disabled={busy}
                onClick={() => run("compose")}
              >
                {kt("saveAndRecompose")}
              </Button>
              <Button
                type="button"
                disabled={busy || editInstruction.length < 2}
                onClick={() => run("apply")}
              >
                {t("coloring.pages.applyToImage")}
              </Button>
            </>
          ) : (
            <Button type="button" disabled={busy} onClick={() => run("compose")}>
              {t("comics.outline.saveAndCompose")}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
