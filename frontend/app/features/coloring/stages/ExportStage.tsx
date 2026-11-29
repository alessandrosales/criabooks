import { type ReactNode, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"

import { Button } from "~/components/ui/button"
import { ExportWorkspace } from "~/features/guide/ExportWorkspace"
import { revisionUrl } from "~/lib/api/client"
import type { ColoringBook } from "~/lib/api/types"
import { JobButton } from "../components"
import { useCoverGeometry, usePreflight } from "../queries"

function buildBookPages(book: ColoringBook, singleSided: boolean): ReactNode[] {
  const out: ReactNode[] = []
  for (const page of book.pages) {
    if (singleSided) {
      out.push(
        <div
          key={`blank-${page.id}`}
          className="flex h-full items-center justify-center p-6 text-center"
        >
          <span className="max-w-[20ch] text-[11px] text-[#9b9387]">
            Verso em branco (evita vazamento ao colorir)
          </span>
        </div>,
      )
    }
    out.push(
      <div key={page.id} className="flex h-full flex-col items-center justify-between gap-2">
        <div className="flex min-h-0 w-full flex-1 items-center justify-center overflow-hidden">
          {page.art_revision_id ? (
            <img
              src={revisionUrl(page.art_revision_id)}
              alt={page.title || `Página ${page.index}`}
              draggable={false}
              className="pointer-events-none max-h-full max-w-full object-contain"
            />
          ) : (
            <span className="text-muted-foreground text-xs">Página ainda sem ilustração</span>
          )}
        </div>
        {page.title && (
          <p className="w-full truncate text-center font-serif text-[#6e6559] text-xs">
            {page.title}
          </p>
        )}
      </div>,
    )
  }
  return out
}

export function ExportStage({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const geometry = useCoverGeometry(book.id)
  const preflight = usePreflight(book.id)
  const [singleSided, setSingleSided] = useState(true)

  const g = geometry.data
  const donePages = book.pages.filter((p) => p.status === "done" && p.art_revision_id).length
  const totalPages = book.pages.length
  const hasPages = donePages > 0
  const allPagesDone = totalPages > 0 && donePages === totalPages
  const hasCover = Boolean(book.cover.revision_id)
  const preflightErrors = preflight.data?.errors ?? []
  const preflightOk = !preflight.isPending && preflightErrors.length === 0

  const bookTitle = book.cover.title.trim() || book.title
  const coverImageUrl = book.cover.revision_id ? revisionUrl(book.cover.revision_id) : undefined
  const blurb =
    book.synopsis.trim() || `${bookTitle} — ${donePages} páginas ilustradas prontas para impressão.`
  const discretePages = useMemo(() => buildBookPages(book, singleSided), [book, singleSided])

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
      to: `/p/${book.id}/pages#cover`,
    },
    {
      id: "preflight",
      ok: preflightOk,
      label: preflight.isPending
        ? t("common.loading")
        : preflightOk
          ? t("coloring.review.ready")
          : t("coloring.review.blocking", { count: preflightErrors.length }),
      to: `/p/${book.id}/pages`,
    },
  ]

  const specs = g
    ? [
        { label: t("coloring.export.pages"), value: g.pages },
        { label: t("coloring.export.spine"), value: g.has_spine ? `${g.spine_mm} mm` : "—" },
        { label: t("coloring.export.bleed"), value: `${g.bleed_mm} mm` },
        { label: t("coloring.export.wrap"), value: `${g.total_w_mm} × ${g.total_h_mm} mm` },
        {
          label: "PDF/X",
          value: g.pdfx_available ? t("coloring.export.yes") : t("coloring.export.noGs"),
        },
      ]
    : []

  return (
    <ExportWorkspace
      publicationId={book.id}
      jobTypes={["coloring.export"]}
      checklist={checklist}
      issues={preflightErrors}
      specsTitle={t("coloring.export.geometry")}
      specsDescription={g?.profile_name}
      specs={specs}
      exports={book.exports}
      filesHint={t("coloring.export.strictHint")}
      files={
        <>
          <div className="flex flex-wrap gap-2">
            <JobButton
              publicationId={book.id}
              job="export"
              payload={{ what: "book" }}
              variant="default"
              disabled={!hasPages}
            >
              {t("coloring.export.preview")}
            </JobButton>
            <JobButton
              publicationId={book.id}
              job="export"
              payload={{ what: "interior" }}
              disabled={!hasPages}
            >
              {t("coloring.export.interior")}
            </JobButton>
            <JobButton
              publicationId={book.id}
              job="export"
              payload={{ what: "cover" }}
              disabled={!hasCover}
            >
              {t("coloring.export.cover")}
            </JobButton>
            <JobButton
              publicationId={book.id}
              job="export"
              payload={{ channel: "epub_fxl" }}
              disabled={!hasPages}
            >
              {t("coloring.export.epub")}
            </JobButton>
          </div>
          {g?.pdfx_available && (
            <div className="flex flex-wrap gap-2">
              <JobButton
                publicationId={book.id}
                job="export"
                payload={{ what: "interior", pdfx: true }}
                disabled={!hasPages}
              >
                {t("coloring.export.interiorPdfx")}
              </JobButton>
              <JobButton
                publicationId={book.id}
                job="export"
                payload={{ what: "cover", pdfx: true }}
                disabled={!hasCover}
              >
                {t("coloring.export.coverPdfx")}
              </JobButton>
            </div>
          )}
        </>
      }
      preview={{
        title: bookTitle,
        blurb,
        synopsis: book.synopsis || undefined,
        coverImageUrl,
        pages: discretePages,
        bookKey: singleSided ? "single" : "double",
        disabled: !hasPages && !hasCover,
        extraControls: (
          <Button
            type="button"
            size="xs"
            variant={singleSided ? "default" : "secondary"}
            onClick={() => setSingleSided((v) => !v)}
          >
            {singleSided ? "Verso em branco: ativo" : "Verso em branco: desligado"}
          </Button>
        ),
      }}
    />
  )
}
