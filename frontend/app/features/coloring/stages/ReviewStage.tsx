import { useTranslation } from "react-i18next"

import { Alert, AlertDescription, AlertTitle } from "~/components/ui/alert"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { QueryState } from "~/features/shell/QueryState"
import type { ColoringBook } from "~/lib/api/types"
import { JobButton } from "../components"
import { useLines, usePageFix, usePreflight, useReading } from "../queries"

export function ReviewStage({ book }: { book: ColoringBook }) {
  return (
    <div className="grid gap-6 2xl:grid-cols-2">
      <div className="2xl:col-span-2">
        <PreflightCard book={book} />
      </div>
      <LinesCard book={book} />
      <ReadingCard book={book} />
    </div>
  )
}

function PreflightCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const preflight = usePreflight(book.id)
  return (
    <Card id="preflight" className="scroll-mt-24">
      <CardHeader>
        <CardTitle>{t("coloring.review.preflight")}</CardTitle>
        {preflight.data && (
          <CardDescription>
            {t("coloring.review.preflightSummary", {
              profile: preflight.data.profile_name,
              pages: preflight.data.print_pages,
              gutter: preflight.data.gutter_mm,
            })}
          </CardDescription>
        )}
        <CardAction>
          <Button size="sm" variant="outline" onClick={() => void preflight.refetch()}>
            {t("coloring.review.recheck")}
          </Button>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <QueryState isPending={preflight.isPending} error={preflight.error}>
          {preflight.data && (
            <>
              {preflight.data.errors.length > 0 ? (
                <Alert variant="destructive">
                  <AlertTitle>
                    {t("coloring.review.blocking", { count: preflight.data.errors.length })}
                  </AlertTitle>
                  <AlertDescription>
                    <ul className="ml-4 list-disc">
                      {preflight.data.errors.map((e) => (
                        <li key={e}>{e}</li>
                      ))}
                    </ul>
                  </AlertDescription>
                </Alert>
              ) : (
                <Alert>
                  <AlertTitle>{t("coloring.review.ready")}</AlertTitle>
                </Alert>
              )}
              <ul className="ml-4 list-disc text-muted-foreground text-sm">
                {(preflight.data.warnings ?? []).map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </>
          )}
        </QueryState>
      </CardContent>
    </Card>
  )
}

function LinesCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const lines = useLines(book.id)
  const fix = usePageFix(book.id)
  const off = (lines.data?.pages ?? []).filter((p) => (p.problems ?? []).length > 0)
  return (
    <Card id="lines" className="scroll-mt-24">
      <CardHeader>
        <CardTitle>{t("coloring.review.lines")}</CardTitle>
        {lines.data && (
          <CardDescription>
            {t("coloring.review.linesStandard", {
              label: lines.data.label,
              min: lines.data.line_min_mm,
              max: lines.data.line_max_mm,
            })}
          </CardDescription>
        )}
        <CardAction>
          <JobButton
            publicationId={book.id}
            job="pages"
            payload={{ page_ids: off.map((p) => p.page_id) }}
            disabled={off.length === 0}
          >
            {t("coloring.review.redoOff", { count: off.length })}
          </JobButton>
        </CardAction>
      </CardHeader>
      <CardContent>
        <QueryState isPending={lines.isPending} error={lines.error}>
          {off.length === 0 ? (
            <p className="text-muted-foreground text-sm">{t("coloring.review.linesOk")}</p>
          ) : (
            <ul className="flex flex-col gap-3 text-sm">
              {off.map((p) => (
                <li
                  key={p.page_id}
                  className="flex flex-wrap items-center justify-between gap-2 border-b pb-2"
                >
                  <span>
                    <Badge variant="outline">
                      {t("coloring.outline.page", { index: p.index })}
                    </Badge>{" "}
                    {(p.problems ?? []).join("; ")}
                  </span>
                  {p.fixable && (
                    <Button
                      size="xs"
                      variant="outline"
                      onClick={() => fix.mutate({ pageId: p.page_id, fix: "thicken" })}
                    >
                      {t("coloring.pages.thicken")}
                    </Button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </QueryState>
      </CardContent>
    </Card>
  )
}

function ReadingCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const reading = useReading(book.id)
  return (
    <Card id="reading" className="scroll-mt-24">
      <CardHeader>
        <CardTitle>{t("coloring.review.reading")}</CardTitle>
        {reading.data && (
          <CardDescription>
            {t("coloring.review.readingStandard", {
              age: reading.data.age_label,
              words: reading.data.word_cap,
              pt: reading.data.font_min_pt,
            })}
          </CardDescription>
        )}
      </CardHeader>
      <CardContent>
        <QueryState isPending={reading.isPending} error={reading.error}>
          {reading.data?.warnings?.length ? (
            <ul className="ml-4 list-disc text-sm">
              {(reading.data.warnings ?? []).map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          ) : (
            <p className="text-muted-foreground text-sm">{t("coloring.review.readingOk")}</p>
          )}
        </QueryState>
      </CardContent>
    </Card>
  )
}
