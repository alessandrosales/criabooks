import { Alert02Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"

import { Alert, AlertDescription, AlertTitle } from "~/components/ui/alert"
import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "~/components/ui/dropdown-menu"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { TERMINAL, useJobs } from "~/features/jobs/queries"
import type { ColoringBook, ColoringPage } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { JobButton, RevisionImage, StatusBadge } from "../components"
import {
  useAnchorActions,
  useLines,
  usePageFix,
  usePreflight,
  useReading,
  useStartJob,
} from "../queries"
import { CoverStage } from "./CoverStage"

type PageLineFinding = {
  problems: string[]
  fixable: boolean
}

export function PagesStage({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const { data: jobs } = useJobs(book.id)
  const [reviewing, setReviewing] = useState(false)
  const lines = useLines(book.id)
  const preflight = usePreflight(book.id)
  const reading = useReading(book.id)

  const done = book.pages.filter((p) => p.status === "done").length
  const pending = book.pages.filter((p) => p.status === "pending" || p.status === "error").length
  const autopilotActive = (jobs ?? []).some(
    (j) => j.type === "coloring.autopilot" && !TERMINAL.has(j.status),
  )

  const startReview = () => {
    setReviewing(true)
    void Promise.all([lines.refetch(), preflight.refetch(), reading.refetch()])
  }

  const lineFindings = new Map<string, PageLineFinding>()
  for (const item of lines.data?.pages ?? []) {
    lineFindings.set(item.page_id, {
      problems: item.problems ?? [],
      fixable: Boolean(item.fixable),
    })
  }
  const offPages = (lines.data?.pages ?? []).filter((p) => (p.problems ?? []).length > 0)
  const preflightErrors = preflight.data?.errors ?? []
  const readingWarnings = reading.data?.warnings ?? []
  const checking = lines.isFetching || preflight.isFetching || reading.isFetching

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
                <Button
                  type="button"
                  size="sm"
                  variant={reviewing ? "secondary" : pending === 0 ? "default" : "outline"}
                  onClick={reviewing ? () => setReviewing(false) : startReview}
                >
                  {reviewing ? t("coloring.review.closeReview") : t("coloring.review.startReview")}
                </Button>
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

      <InlineJobStatus publicationId={book.id} types={["coloring.page", "coloring.pages"]} />

      {reviewing && (
        <Alert
          variant={offPages.length > 0 || preflightErrors.length > 0 ? "destructive" : "default"}
        >
          <AlertTitle className="flex flex-wrap items-center justify-between gap-2">
            <span>
              {checking
                ? t("common.loading")
                : offPages.length > 0 || preflightErrors.length > 0
                  ? t("coloring.review.inlineIssues", {
                      count: offPages.length + preflightErrors.length,
                    })
                  : t("coloring.review.inlineOk")}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              {offPages.length > 0 && (
                <JobButton
                  publicationId={book.id}
                  job="pages"
                  size="xs"
                  payload={{ page_ids: offPages.map((p) => p.page_id) }}
                >
                  {t("coloring.review.redoOff", { count: offPages.length })}
                </JobButton>
              )}
              <Button type="button" size="xs" variant="outline" onClick={startReview}>
                {t("coloring.review.recheck")}
              </Button>
            </div>
          </AlertTitle>
          {(preflightErrors.length > 0 || readingWarnings.length > 0) && (
            <AlertDescription>
              <ul className="mt-1 ml-4 list-disc text-xs">
                {preflightErrors.map((err) => (
                  <li key={err}>{err}</li>
                ))}
                {readingWarnings.map((warn) => (
                  <li key={warn}>{warn}</li>
                ))}
              </ul>
            </AlertDescription>
          )}
        </Alert>
      )}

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
                reviewing={reviewing}
                finding={lineFindings.get(page.id)}
              />
            </li>
          ))}
        </ul>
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
  reviewing,
  finding,
}: {
  book: ColoringBook
  page: ColoringPage
  reviewing: boolean
  finding?: PageLineFinding
}) {
  const { t } = useTranslation()
  const start = useStartJob(book.id)
  const fix = usePageFix(book.id)
  const anchor = useAnchorActions(book.id)
  const hasProblems = reviewing && (finding?.problems.length ?? 0) > 0
  const reviewPassed = reviewing && page.status === "done" && finding !== undefined && !hasProblems

  return (
    <div
      className={cn(
        "flex h-full flex-col gap-2 border p-3 transition-colors",
        hasProblems && "border-destructive/60 bg-destructive/5",
        reviewPassed && "border-mint-deep bg-mint-soft/25",
      )}
    >
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="truncate font-semibold">
          {page.index}. {page.title || t("coloring.pages.untitled")}
        </span>
        {reviewPassed ? (
          <Badge variant="secondary" className="gap-1 bg-mint text-deep">
            <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.4} aria-hidden />
            {t("coloring.review.pageOk")}
          </Badge>
        ) : hasProblems ? (
          <Badge variant="destructive" className="gap-1">
            <HugeiconsIcon icon={Alert02Icon} size={12} strokeWidth={2.2} aria-hidden />
            {t("coloring.review.pageIssues", { count: finding?.problems.length ?? 0 })}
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
      />
      {hasProblems && (
        <div className="flex flex-col gap-2 rounded-md border border-destructive/30 bg-surface p-2.5 text-xs">
          <ul className="ml-4 list-disc text-destructive">
            {(finding?.problems ?? []).map((prob) => (
              <li key={prob}>{prob}</li>
            ))}
          </ul>
          {finding?.fixable && (
            <Button
              size="xs"
              variant="outline"
              className="w-fit"
              onClick={() => fix.mutate({ pageId: page.id, fix: "thicken" })}
            >
              {t("coloring.pages.thicken")}
            </Button>
          )}
        </div>
      )}
      {page.caption_text && (
        <p className="line-clamp-2 text-muted-foreground text-xs">“{page.caption_text}”</p>
      )}
      {page.error && <p className="line-clamp-3 text-destructive text-xs">{page.error}</p>}
      {page.line_main_mm != null && (
        <p className="text-muted-foreground text-xs">
          {t("coloring.pages.line", { mm: page.line_main_mm })}
        </p>
      )}
      <div className="mt-auto flex gap-2">
        <Button
          size="xs"
          variant={page.art_revision_id ? "outline" : "default"}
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
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </div>
  )
}
