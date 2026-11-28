import { Alert02Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"
import { toast } from "sonner"

import { Alert, AlertTitle } from "~/components/ui/alert"
import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { Checkbox } from "~/components/ui/checkbox"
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
import { Textarea } from "~/components/ui/textarea"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobs } from "~/features/jobs/queries"
import type { ColoringBook, ColoringPage } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { JobButton, RevisionImage, StatusBadge } from "../components"
import { useAnchorActions, usePageFix, usePatchPage, useStartJob } from "../queries"
import { CoverStage } from "./CoverStage"

type PageReview = NonNullable<ColoringPage["review"]>
type ScriptTarget = { page: ColoringPage; instruction: string }

/** The failed checks of a page review, as short human lines. */
function useReviewProblems() {
  const { t } = useTranslation()
  return (review: PageReview | null | undefined): string[] => {
    if (!review) return []
    if (review.error) return [t("coloring.review.failed", { error: review.error })]
    const out: string[] = []
    if (review.text && !review.text.ok) {
      const expected = review.expected_text
        ? t("coloring.review.textExpected", { text: review.expected_text })
        : t("coloring.review.textNone")
      const found = review.text.found
        ? t("coloring.review.textFound", { text: review.text.found })
        : ""
      out.push(
        [t("coloring.review.text"), expected, found, review.text.notes].filter(Boolean).join(" "),
      )
    }
    if (review.deformation && !review.deformation.ok) {
      out.push(`${t("coloring.review.deformation")} ${review.deformation.notes}`.trim())
    }
    if (review.style && !review.style.ok) {
      out.push(`${t("coloring.review.style")} ${review.style.notes}`.trim())
    }
    return out
  }
}

export function PagesStage({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const { data: jobs } = useJobs(book.id)
  const [script, setScript] = useState<ScriptTarget | null>(null)
  const problemsOf = useReviewProblems()

  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.filter((p) => p.status === "pending" || p.status === "error").length
  const active = (type: string) =>
    (jobs ?? []).some((j) => j.type === type && !TERMINAL.has(j.status))
  const autopilotActive = active("coloring.autopilot")
  const reviewActive = active("coloring.review")

  const illustrated = book.pages.filter((p) => p.art_revision_id)
  const reviewed = illustrated.filter((p) => p.review)
  const flagged = reviewed.filter((p) => !p.review?.ok)
  const unreviewed = illustrated.filter((p) => !p.review)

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
              {t("coloring.hub.goIdentity")}
              <Arrow />
            </Link>
          ) : (
            <>
              {pending > 0 && !autopilotActive && (
                <JobButton publicationId={book.id} job="pages" variant="default">
                  {t("coloring.pages.generatePending", { count: pending })}
                </JobButton>
              )}
              {done > 0 && (
                <JobButton
                  publicationId={book.id}
                  job="review"
                  variant={pending === 0 && reviewed.length === 0 ? "default" : "outline"}
                  disabled={reviewActive}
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
        types={["coloring.page", "coloring.pages", "coloring.page_edit", "coloring.review"]}
      />

      {reviewed.length > 0 && !reviewActive && (
        <Alert variant={flagged.length > 0 ? "destructive" : "default"}>
          <AlertTitle className="flex flex-wrap items-center justify-between gap-2">
            <span>
              {flagged.length > 0
                ? t("coloring.review.inlineIssues", { count: flagged.length })
                : t("coloring.review.inlineOk")}
              {unreviewed.length > 0 &&
                ` ${t("coloring.review.unreviewed", { count: unreviewed.length })}`}
            </span>
            {flagged.length > 0 && (
              <JobButton
                publicationId={book.id}
                job="pages"
                size="xs"
                payload={{ page_ids: flagged.map((p) => p.id) }}
              >
                {t("coloring.review.redoFlagged", { count: flagged.length })}
              </JobButton>
            )}
          </AlertTitle>
        </Alert>
      )}

      {book.book_review && !reviewActive && <BookPartsReview book={book} />}

      {book.pages.length === 0 ? (
        <p className="text-muted-foreground text-sm">{t("coloring.pages.empty")}</p>
      ) : (
        <ul
          id="grid"
          className="grid scroll-mt-24 gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4"
        >
          {book.pages.map((page) => (
            <li key={page.id}>
              <PageCard
                book={book}
                page={page}
                problems={problemsOf(page.review)}
                onOpenScript={(instruction = "") => setScript({ page, instruction })}
              />
            </li>
          ))}
        </ul>
      )}

      {script && (
        <PageScriptDialog
          key={script.page.id}
          book={book}
          page={book.pages.find((p) => p.id === script.page.id) ?? script.page}
          initialInstruction={script.instruction}
          onClose={() => setScript(null)}
        />
      )}

      <section id="cover" className="flex scroll-mt-28 flex-col gap-4 border-t pt-6">
        <div className="flex flex-col gap-1">
          <h2 className="font-heading text-xl font-semibold tracking-[-0.02em] text-ink sm:text-2xl">
            {t("coloring.cover.title")}
          </h2>
          <p className="text-sm text-ink-soft">{t("coloring.hub.cover.lede")}</p>
        </div>
        <InlineJobStatus publicationId={book.id} types={["coloring.cover", "coloring.finishing"]} />
        <CoverStage book={book} />
      </section>
    </div>
  )
}

function PageCard({
  book,
  page,
  problems,
  onOpenScript,
}: {
  book: ColoringBook
  page: ColoringPage
  problems: string[]
  onOpenScript: (instruction?: string) => void
}) {
  const { t } = useTranslation()
  const start = useStartJob(book.id)
  const fix = usePageFix(book.id)
  const anchor = useAnchorActions(book.id)
  const review = page.review
  const hasProblems = problems.length > 0
  const reviewPassed = Boolean(review?.ok) && page.status === "done"
  const fixable = review && !review.error && hasProblems
  const ai = useAiBusy(book.id)
  const target = `page:${page.id}`
  const busy = ai.isBusy(target) || page.status === "generating"

  return (
    <div
      className={cn(
        "flex h-full flex-col gap-2 border p-3 transition-colors",
        busy && "border-mint-deep",
        hasProblems && "border-destructive/60 bg-destructive/5",
        reviewPassed && "border-mint-deep bg-mint-soft/25",
      )}
    >
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="truncate font-semibold">
          {page.index}. {page.title || t("coloring.pages.untitled")}
        </span>
        {busy ? (
          <StatusBadge status={page.status} />
        ) : reviewPassed ? (
          <Badge variant="secondary" className="gap-1 bg-mint text-deep">
            <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.4} aria-hidden />
            {t("coloring.review.pageOk")}
          </Badge>
        ) : hasProblems ? (
          <Badge variant="destructive" className="gap-1">
            <HugeiconsIcon icon={Alert02Icon} size={12} strokeWidth={2.2} aria-hidden />
            {t("coloring.review.pageIssues", { count: problems.length })}
          </Badge>
        ) : (
          <StatusBadge status={page.status} />
        )}
      </div>
      <RevisionImage
        revisionId={page.art_revision_id}
        alt={page.title}
        className="aspect-[17/22] w-full border"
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
          {fixable && (
            <Button
              size="xs"
              variant="outline"
              className="w-fit"
              onClick={() => onOpenScript(problems.join("\n"))}
            >
              {t("coloring.review.fixWithAi")}
            </Button>
          )}
        </div>
      )}
      {page.prompt && <p className="line-clamp-3 text-muted-foreground text-xs">{page.prompt}</p>}
      {page.caption_text && (
        <p className="line-clamp-2 text-muted-foreground text-xs">“{page.caption_text}”</p>
      )}
      {page.error && <p className="line-clamp-3 text-destructive text-xs">{page.error}</p>}
      <div className="mt-auto flex flex-wrap gap-2">
        <Button size="xs" variant="default" onClick={() => onOpenScript()}>
          {t("coloring.pages.script")}
        </Button>
        <Button
          size="xs"
          variant="outline"
          onClick={() => start.mutate({ job: "page", payload: { page_id: page.id } })}
        >
          {page.art_revision_id ? t("coloring.pages.regenerate") : t("coloring.pages.generate")}
        </Button>
        {page.art_revision_id && (
          <DropdownMenu>
            <DropdownMenuTrigger render={<Button size="xs" variant="ghost" />}>
              {t("coloring.pages.more")}
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <DropdownMenuItem onClick={() => fix.mutate({ pageId: page.id, fix: "thicken" })}>
                {t("coloring.pages.thicken")}
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => fix.mutate({ pageId: page.id, fix: "reprocess" })}>
                {t("coloring.pages.reprocess")}
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => anchor.mutate({ kind: "page", pageId: page.id })}>
                {t("coloring.pages.useAsAnchor")}
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={() =>
                  start.mutate({ job: "page", payload: { page_id: page.id, candidates: 3 } })
                }
              >
                {t("coloring.pages.bestOf3")}
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={() => start.mutate({ job: "review", payload: { page_ids: [page.id] } })}
              >
                {t("coloring.review.reviewPage")}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </div>
  )
}

/** The page's script, editable in place; changes can be applied to the drawing itself. */
function PageScriptDialog({
  book,
  page,
  initialInstruction,
  onClose,
}: {
  book: ColoringBook
  page: ColoringPage
  initialInstruction: string
  onClose: () => void
}) {
  const { t } = useTranslation()
  const patch = usePatchPage(book.id)
  const start = useStartJob(book.id)
  const [title, setTitle] = useState(page.title)
  const [prompt, setPrompt] = useState(page.prompt)
  const [caption, setCaption] = useState(page.caption_text)
  const [cast, setCast] = useState<string[]>(page.character_ids)
  const [instruction, setInstruction] = useState(initialInstruction)
  const hasArt = Boolean(page.art_revision_id)
  const busy = patch.isPending || start.isPending || page.status === "generating"

  const sceneChanged = prompt.trim() !== page.prompt.trim()
  const captionChanged = caption.trim() !== page.caption_text.trim()
  const castChanged =
    cast.length !== page.character_ids.length || cast.some((id) => !page.character_ids.includes(id))
  const dirty = title.trim() !== page.title.trim() || sceneChanged || captionChanged || castChanged

  /** The edit sent to the image model: the typed change, or the script changes themselves. */
  const editInstruction = () => {
    if (instruction.trim()) return instruction.trim()
    const parts: string[] = []
    if (sceneChanged) parts.push(t("coloring.pages.editScene", { scene: prompt.trim() }))
    if (captionChanged && book.caption_enabled)
      parts.push(t("coloring.pages.editCaption", { caption: caption.trim() }))
    if (castChanged) {
      const names = book.characters.filter((c) => cast.includes(c.id)).map((c) => c.name)
      parts.push(t("coloring.pages.editCast", { names: names.join(", ") || "—" }))
    }
    return parts.join(" ")
  }
  const canApply = hasArt && editInstruction().length > 1

  const saveScript = () =>
    dirty
      ? patch.mutateAsync({
          pageId: page.id,
          title,
          prompt,
          caption_text: caption,
          character_ids: cast,
        })
      : Promise.resolve()

  const run = (action: "save" | "apply" | "generate") => {
    const text = editInstruction()
    void saveScript()
      .then(() => {
        if (action === "apply") {
          return start.mutateAsync({
            job: "page_edit",
            payload: { page_id: page.id, instruction: text },
          })
        }
        if (action === "generate") {
          return start.mutateAsync({ job: "page", payload: { page_id: page.id } })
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
      <DialogContent className="max-h-[92vh] overflow-y-auto sm:max-w-4xl">
        <DialogHeader>
          <DialogTitle>
            {t("coloring.outline.page", { index: page.index })}
            {page.title ? ` · ${page.title}` : ""}
          </DialogTitle>
          <DialogDescription>
            {hasArt ? t("coloring.pages.scriptHint") : t("coloring.pages.scriptHintNoArt")}
          </DialogDescription>
        </DialogHeader>

        <div className="grid gap-6 md:grid-cols-[minmax(0,18rem)_minmax(0,1fr)]">
          <div className="flex flex-col gap-2">
            <RevisionImage
              revisionId={page.art_revision_id}
              alt={page.title}
              className="aspect-[17/22] w-full border"
              fallback={t("coloring.pages.noArt")}
            />
            {page.beat && <p className="text-muted-foreground text-xs">{page.beat}</p>}
          </div>

          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="script-title">{t("coloring.outline.pageTitle")}</FieldLabel>
              <Input id="script-title" value={title} onChange={(e) => setTitle(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel htmlFor="script-scene">{t("coloring.outline.scene")}</FieldLabel>
              <Textarea
                id="script-scene"
                rows={5}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="script-caption">{t("coloring.outline.caption")}</FieldLabel>
              <Input
                id="script-caption"
                value={caption}
                onChange={(e) => setCaption(e.target.value)}
              />
            </Field>
            {book.characters.length > 0 && (
              <fieldset className="flex flex-wrap gap-4 text-sm">
                <legend className="mb-2 font-semibold text-xs uppercase tracking-widest">
                  {t("coloring.outline.cast")}
                </legend>
                {book.characters.map((c) => (
                  <Field key={c.id} orientation="horizontal" className="w-auto">
                    <Checkbox
                      id={`script-cast-${c.id}`}
                      checked={cast.includes(c.id)}
                      onCheckedChange={(on) =>
                        setCast(on ? [...cast, c.id] : cast.filter((id) => id !== c.id))
                      }
                    />
                    <FieldLabel htmlFor={`script-cast-${c.id}`}>{c.name}</FieldLabel>
                  </Field>
                ))}
              </fieldset>
            )}
            {hasArt && (
              <Field className="border-t pt-4">
                <FieldLabel htmlFor="script-change">{t("coloring.pages.changeLabel")}</FieldLabel>
                <Textarea
                  id="script-change"
                  rows={3}
                  value={instruction}
                  placeholder={t("coloring.pages.changePlaceholder")}
                  onChange={(e) => setInstruction(e.target.value)}
                />
                <FieldDescription>{t("coloring.pages.changeHint")}</FieldDescription>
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
            <Button type="button" disabled={busy || !canApply} onClick={() => run("apply")}>
              {t("coloring.pages.applyToImage")}
            </Button>
          ) : (
            <Button type="button" disabled={busy} onClick={() => run("generate")}>
              {t("coloring.pages.saveAndGenerate")}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** AI review of everything around the pages: covers, spine, cover size, opening pages. */
function BookPartsReview({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const review = book.book_review
  if (!review) return null
  const flagged = review.items.filter((item) => !item.ok)
  return (
    <section className="flex flex-col gap-3 border bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-col gap-0.5">
          <h3 className="font-heading font-semibold text-base">
            {t("coloring.review.partsTitle")}
          </h3>
          <p className="text-muted-foreground text-xs">
            {flagged.length > 0
              ? t("coloring.review.partsIssues", { count: flagged.length })
              : t("coloring.review.partsOk")}
          </p>
        </div>
        {review.stale && (
          <div className="flex items-center gap-2">
            <Badge variant="outline">{t("coloring.review.stale")}</Badge>
            <JobButton publicationId={book.id} job="review" size="xs">
              {t("coloring.review.recheck")}
            </JobButton>
          </div>
        )}
      </div>
      <ul className="grid gap-2 md:grid-cols-2 xl:grid-cols-3">
        {review.items.map((item) => {
          const problems = item.error
            ? [t("coloring.review.failed", { error: item.error })]
            : (item.checks ?? [])
                .filter((c) => !c.ok)
                .map((c) =>
                  [
                    `${c.label}:`,
                    c.notes,
                    c.found ? t("coloring.review.textFound", { text: c.found }) : "",
                  ]
                    .filter(Boolean)
                    .join(" "),
                )
          const info = (item.checks ?? []).find((c) => c.name === "size" && c.ok)?.notes
          return (
            <li
              key={item.key}
              className={cn(
                "flex flex-col gap-1.5 border p-3 text-xs",
                item.ok
                  ? "border-mint-deep bg-mint-soft/25"
                  : "border-destructive/50 bg-destructive/5",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-sm">{item.label}</span>
                {item.ok ? (
                  <Badge variant="secondary" className="gap-1 bg-mint text-deep">
                    <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.4} aria-hidden />
                    {t("coloring.review.pageOk")}
                  </Badge>
                ) : (
                  <Badge variant="destructive" className="gap-1">
                    <HugeiconsIcon icon={Alert02Icon} size={12} strokeWidth={2.2} aria-hidden />
                    {t("coloring.review.pageIssues", { count: Math.max(1, problems.length) })}
                  </Badge>
                )}
              </div>
              {problems.length > 0 && (
                <ul className="ml-4 list-disc text-destructive">
                  {problems.map((p) => (
                    <li key={p}>{p}</li>
                  ))}
                </ul>
              )}
              {info && <p className="text-muted-foreground">{info}</p>}
            </li>
          )
        })}
      </ul>
      {(review.missing ?? []).map((m) => (
        <p key={m} className="text-muted-foreground text-xs">
          {m}
        </p>
      ))}
    </section>
  )
}
