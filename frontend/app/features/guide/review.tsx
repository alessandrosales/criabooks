import { Alert02Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"

import { Alert, AlertTitle } from "~/components/ui/alert"
import { Badge } from "~/components/ui/badge"

/** An AI review stored on a page/chapter: one {ok, notes} entry per check. */
export type AiReview = {
  ok?: boolean
  error?: string
  [check: string]: unknown
}

type Check = { ok?: boolean; notes?: string; found?: string }

/** The failed checks of a review as short human lines, labelled per Kind. */
export function useReviewProblems(labels: Record<string, string>) {
  const { t } = useTranslation()
  return (review: AiReview | null | undefined): string[] => {
    if (!review) return []
    if (review.error) return [t("coloring.review.failed", { error: review.error })]
    const out: string[] = []
    for (const [key, label] of Object.entries(labels)) {
      const check = review[key] as Check | undefined
      if (check && check.ok === false) {
        const found = check.found ? ` ${t("coloring.review.textFound", { text: check.found })}` : ""
        out.push(`${label}: ${check.notes ?? ""}${found}`.trim())
      }
    }
    if (out.length === 0 && review.ok === false) out.push(t("guide.aiReview.flagged"))
    return out
  }
}

/** Page badge: review passed, problems found, or the plain status. */
export function ReviewBadge({
  passed,
  problems,
  fallback,
}: {
  passed: boolean
  problems: number
  fallback: ReactNode
}) {
  const { t } = useTranslation()
  if (problems > 0) {
    return (
      <Badge variant="destructive" className="gap-1">
        <HugeiconsIcon icon={Alert02Icon} size={12} strokeWidth={2.2} aria-hidden />
        {t("coloring.review.pageIssues", { count: problems })}
      </Badge>
    )
  }
  if (passed) {
    return (
      <Badge variant="secondary" className="gap-1 bg-mint text-deep">
        <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.4} aria-hidden />
        {t("coloring.review.pageOk")}
      </Badge>
    )
  }
  return <>{fallback}</>
}

/** Summary of the last AI review run over the pages. */
export function ReviewSummary({
  reviewed,
  flagged,
  unreviewed,
  okText,
  action,
}: {
  reviewed: number
  flagged: number
  unreviewed: number
  okText: string
  action?: ReactNode
}) {
  const { t } = useTranslation()
  if (reviewed === 0) return null
  return (
    <Alert variant={flagged > 0 ? "destructive" : "default"}>
      <AlertTitle className="flex flex-wrap items-center justify-between gap-2">
        <span>
          {flagged > 0 ? t("guide.aiReview.issues", { count: flagged }) : okText}
          {unreviewed > 0 && ` ${t("guide.aiReview.unreviewed", { count: unreviewed })}`}
        </span>
        {flagged > 0 && action}
      </AlertTitle>
    </Alert>
  )
}
