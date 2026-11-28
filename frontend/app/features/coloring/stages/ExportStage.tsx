import {
  Alert02Icon,
  ArrowLeft01Icon,
  ArrowRight01Icon,
  BookOpen01Icon,
  Cancel01Icon,
  Tick02Icon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useMemo, useRef, useState } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"

import { Book, type BookHandle } from "~/components/bookshelf"
import { BrandMark } from "~/components/brand-mark"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "~/components/ui/item"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { revisionUrl } from "~/lib/api/client"
import type { ColoringBook } from "~/lib/api/types"
import { JobButton } from "../components"
import { useCoverGeometry, usePreflight } from "../queries"

const dateFormat = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" })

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
            <span className="text-xs text-muted-foreground">Página ainda sem ilustração</span>
          )}
        </div>
        {page.title && (
          <p className="w-full truncate text-center font-serif text-xs text-[#6e6559]">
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
  const [lightboxOpen, setLightboxOpen] = useState(false)
  const [singleSided, setSingleSided] = useState(true)
  const bookRef = useRef<BookHandle>(null)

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

  return (
    <div className="flex flex-col gap-6">
      <InlineJobStatus publicationId={book.id} types={["coloring.export"]} />

      <div className="grid gap-6 xl:grid-cols-2">
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>{t("coloring.export.checklistTitle")}</CardTitle>
              <CardDescription>{t("coloring.export.checklistHint")}</CardDescription>
              <CardAction>
                <Button
                  type="button"
                  size="sm"
                  variant="default"
                  disabled={!hasPages && !hasCover}
                  onClick={() => setLightboxOpen(true)}
                  className="gap-1.5"
                >
                  <HugeiconsIcon icon={BookOpen01Icon} size={15} strokeWidth={2} aria-hidden />
                  {t("coloring.export.viewBook")}
                </Button>
              </CardAction>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <ul className="flex flex-col gap-2">
                {checklist.map((item) => (
                  <li key={item.id}>
                    <Link
                      to={item.to}
                      className="flex items-center justify-between gap-3 rounded-lg border px-3 py-2.5 text-sm transition-colors hover:bg-surface"
                    >
                      <span className="flex items-center gap-2.5">
                        <span
                          className={
                            item.ok
                              ? "inline-flex size-5 shrink-0 items-center justify-center rounded-full bg-deep text-on-deep"
                              : "inline-flex size-5 shrink-0 items-center justify-center rounded-full bg-amber-100 text-amber-800"
                          }
                        >
                          <HugeiconsIcon
                            icon={item.ok ? Tick02Icon : Alert02Icon}
                            size={12}
                            strokeWidth={2.4}
                            aria-hidden
                          />
                        </span>
                        <span className="text-ink">{item.label}</span>
                      </span>
                      <Badge variant={item.ok ? "secondary" : "outline"}>
                        {item.ok ? t("coloring.hub.has") : t("coloring.status.pending")}
                      </Badge>
                    </Link>
                  </li>
                ))}
              </ul>
              {preflightErrors.length > 0 && (
                <ul className="ml-5 list-disc text-xs text-destructive">
                  {preflightErrors.map((err) => (
                    <li key={err}>{err}</li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>{t("coloring.export.files")}</CardTitle>
              <CardDescription>{t("coloring.export.filesHint")}</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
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
              <p className="text-muted-foreground text-xs">{t("coloring.export.strictHint")}</p>
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>{t("coloring.export.geometry")}</CardTitle>
              {g && <CardDescription>{g.profile_name}</CardDescription>}
            </CardHeader>
            <CardContent>
              {g && (
                <dl className="grid grid-cols-2 gap-2 text-sm">
                  <dt className="text-muted-foreground">{t("coloring.export.pages")}</dt>
                  <dd>{g.pages}</dd>
                  <dt className="text-muted-foreground">{t("coloring.export.spine")}</dt>
                  <dd>{g.has_spine ? `${g.spine_mm} mm` : "—"}</dd>
                  <dt className="text-muted-foreground">{t("coloring.export.bleed")}</dt>
                  <dd>{g.bleed_mm} mm</dd>
                  <dt className="text-muted-foreground">{t("coloring.export.wrap")}</dt>
                  <dd>
                    {g.total_w_mm} × {g.total_h_mm} mm
                  </dd>
                  <dt className="text-muted-foreground">PDF/X</dt>
                  <dd>{g.pdfx_available ? t("coloring.export.yes") : t("coloring.export.noGs")}</dd>
                </dl>
              )}
            </CardContent>
          </Card>

          <Card id="files" className="scroll-mt-24">
            <CardHeader>
              <CardTitle>{t("coloring.export.history")}</CardTitle>
            </CardHeader>
            <CardContent>
              {book.exports.length === 0 ? (
                <p className="text-muted-foreground text-sm">{t("coloring.export.none")}</p>
              ) : (
                <ItemGroup className="gap-2">
                  {book.exports.map((file) => (
                    <Item key={file.revision_id} variant="outline" size="sm">
                      <ItemContent>
                        <ItemTitle>{file.name}</ItemTitle>
                        <ItemDescription>
                          {dateFormat.format(new Date(file.created_at))} ·{" "}
                          {(file.byte_size / 1024 / 1024).toFixed(1)} MB
                        </ItemDescription>
                      </ItemContent>
                      <ItemActions>
                        <a
                          href={revisionUrl(file.revision_id)}
                          download={file.name}
                          className={buttonVariants({ size: "sm", variant: "outline" })}
                        >
                          {t("coloring.export.download")}
                        </a>
                      </ItemActions>
                    </Item>
                  ))}
                </ItemGroup>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {lightboxOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={bookTitle}
          className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
        >
          <div className="mb-3 flex w-full max-w-5xl items-center justify-between text-white">
            <div className="flex flex-col">
              <span className="font-heading text-sm font-medium">{bookTitle}</span>
              <span className="text-xs text-white/70">{t("coloring.export.lightboxDragHint")}</span>
            </div>
            <Button
              type="button"
              size="sm"
              variant="secondary"
              onClick={() => setLightboxOpen(false)}
              className="gap-1.5"
            >
              <HugeiconsIcon icon={Cancel01Icon} size={14} strokeWidth={2.2} aria-hidden />
              {t("coloring.export.closeLightbox")}
            </Button>
          </div>
          <Book
            key={singleSided ? "single" : "double"}
            controlsRef={bookRef}
            cloth="#004f3e"
            foil="#f6f5ef"
            title={bookTitle}
            author="Criabooks"
            series={bookTitle}
            blurb={blurb}
            runningHead={bookTitle}
            coverImage={coverImageUrl}
            paperClass="bg-white text-[#221e19]"
            pages={discretePages}
            autoOpen
            closeOnOutsideClick={false}
            front={
              <div className="flex h-full flex-col items-center justify-between py-6 text-center">
                <div className="flex flex-1 flex-col items-center justify-center gap-4">
                  <h2 className="font-serif text-2xl leading-tight text-[#221e19]">{bookTitle}</h2>
                  {book.synopsis && (
                    <p className="max-w-xs text-xs leading-relaxed text-[#6e6559]">
                      {book.synopsis}
                    </p>
                  )}
                </div>
                <BrandMark variant="vertical" className="h-10 w-auto opacity-90" />
              </div>
            }
            back={
              <div className="flex h-full flex-col items-center justify-between py-6 text-center">
                <div className="flex flex-1 flex-col items-center justify-center gap-3">
                  <p className="font-serif text-lg text-[#221e19]">{bookTitle}</p>
                  <p className="max-w-xs text-xs leading-relaxed text-[#6e6559]">{blurb}</p>
                </div>
                <BrandMark variant="horizontal" className="h-5 w-auto opacity-85" />
              </div>
            }
          />
          <div
            onPointerDown={(e) => e.stopPropagation()}
            className="mt-4 flex flex-wrap items-center justify-center gap-2 rounded-full border border-white/15 bg-black/55 px-3 py-2 text-white backdrop-blur-md"
          >
            <Button
              type="button"
              size="xs"
              variant="secondary"
              onClick={() => bookRef.current?.showFrontCover()}
            >
              Capa
            </Button>
            <Button
              type="button"
              size="xs"
              variant="secondary"
              onClick={() => bookRef.current?.prev()}
              className="gap-1"
            >
              <HugeiconsIcon icon={ArrowLeft01Icon} size={13} strokeWidth={2.2} aria-hidden />
              Anterior
            </Button>
            <Button
              type="button"
              size="xs"
              variant="secondary"
              onClick={() => bookRef.current?.next()}
              className="gap-1"
            >
              Próxima
              <HugeiconsIcon icon={ArrowRight01Icon} size={13} strokeWidth={2.2} aria-hidden />
            </Button>
            <Button
              type="button"
              size="xs"
              variant="secondary"
              onClick={() => bookRef.current?.showBackCover()}
            >
              Contracapa
            </Button>
            <span aria-hidden className="mx-1 h-4 w-px bg-white/25" />
            <Button
              type="button"
              size="xs"
              variant={singleSided ? "default" : "secondary"}
              onClick={() => setSingleSided((v) => !v)}
            >
              {singleSided ? "Verso em branco: ativo" : "Verso em branco: desligado"}
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
