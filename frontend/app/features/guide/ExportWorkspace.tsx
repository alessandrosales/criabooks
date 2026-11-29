import {
  Alert02Icon,
  ArrowLeft01Icon,
  ArrowRight01Icon,
  BookOpen01Icon,
  Cancel01Icon,
  Tick02Icon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useEffect, useRef, useState } from "react"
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
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "~/components/ui/item"
import { Spinner } from "~/components/ui/spinner"
import { Textarea } from "~/components/ui/textarea"
import { RevisionImage, StatusBadge } from "~/features/coloring/components"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import { revisionUrl } from "~/lib/api/client"
import type { BookCover, CoverGeometry } from "~/lib/api/types"

const dateFormat = new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" })

function formatBytes(bytes: number): string {
  if (bytes >= 1024 * 1024 * 0.1) {
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  }
  return `${Math.max(1, Math.round(bytes / 1024))} KB`
}

export type ExportChecklistItem = {
  id: string
  ok: boolean
  label: string
  to: string
}

export type ExportSpecRow = {
  label: string
  value: ReactNode
}

export type ExportFileItem = {
  name: string
  revision_id: string
  byte_size: number
  created_at?: string
}

export type BookPreviewConfig = {
  title: string
  blurb: string
  synopsis?: string
  coverImageUrl?: string
  /** Discrete rendered pages (coloring, puzzles, papercraft, comics). */
  pages?: ReactNode[]
  /** Flowing text content (prose, workbook, tutorial, etc.), paginated automatically by Book. */
  children?: ReactNode
  /** Key to remount Book when layout toggles change (e.g. single-sided or answer key). */
  bookKey?: string
  /** Optional extra controls rendered in the bottom pill bar of the 3D viewer. */
  extraControls?: ReactNode
  /** Disable the "Ver livro" button when there is no generated content yet. */
  disabled?: boolean
}

export function buildGeometrySpecs(
  g: CoverGeometry | undefined,
  t: (key: string) => string,
  extra: ExportSpecRow[] = [],
): ExportSpecRow[] {
  if (!g) return extra
  return [
    { label: t("coloring.export.pages"), value: g.pages },
    { label: t("coloring.export.spine"), value: g.has_spine ? `${g.spine_mm} mm` : "—" },
    { label: t("coloring.export.bleed"), value: `${g.bleed_mm} mm` },
    { label: t("coloring.export.wrap"), value: `${g.total_w_mm} × ${g.total_h_mm} mm` },
    {
      label: "PDF/X",
      value: g.pdfx_available ? t("coloring.export.yes") : t("coloring.export.noGs"),
    },
    ...extra,
  ]
}

export function ExportCoverCard({
  publicationId,
  bookTitle,
  cover,
  saving,
  generating,
  onSave,
  onGenerate,
}: {
  publicationId: string
  bookTitle: string
  cover: BookCover
  saving: boolean
  generating: boolean
  onSave: (body: { title: string; prompt: string }) => void
  onGenerate: () => void
}) {
  const { t } = useTranslation()
  const ai = useAiBusy(publicationId)
  const coverBusy = generating || ai.isBusy("cover") || cover.status === "generating"
  const [title, setTitle] = useState(cover.title)
  const [prompt, setPrompt] = useState(cover.prompt)

  useEffect(() => {
    setTitle(cover.title)
    setPrompt(cover.prompt)
  }, [cover.title, cover.prompt])

  const dirty = title !== cover.title || prompt !== cover.prompt

  return (
    <div
      id="cover"
      className="grid scroll-mt-24 gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,22rem)]"
    >
      <Card>
        <CardHeader>
          <CardTitle>{t("coloring.cover.title")}</CardTitle>
          <CardDescription>{t("coloring.cover.hint")}</CardDescription>
          <CardAction>
            {coverBusy ? (
              <Badge variant="secondary" className="gap-1.5">
                <Spinner className="size-3" aria-hidden />
                {t("coloring.status.generating")}
              </Badge>
            ) : (
              <StatusBadge status={cover.status} />
            )}
          </CardAction>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor={`cover-title-${publicationId}`}>
                {t("coloring.cover.bookTitle")}
              </FieldLabel>
              <Input
                id={`cover-title-${publicationId}`}
                value={title}
                placeholder={bookTitle}
                onChange={(e) => setTitle(e.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor={`cover-prompt-${publicationId}`}>
                {t("coloring.cover.direction")}
              </FieldLabel>
              <Textarea
                id={`cover-prompt-${publicationId}`}
                value={prompt}
                rows={4}
                onChange={(e) => setPrompt(e.target.value)}
              />
              <FieldDescription>{t("coloring.cover.directionHint")}</FieldDescription>
            </Field>
            {cover.error && <p className="text-destructive text-sm">{cover.error}</p>}
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                disabled={!dirty || saving}
                onClick={() => onSave({ title, prompt })}
              >
                {saving && <Spinner className="size-3.5" aria-hidden />}
                {t("common.save")}
              </Button>
              <Button
                type="button"
                variant="default"
                disabled={dirty || coverBusy}
                aria-busy={coverBusy || undefined}
                onClick={onGenerate}
              >
                {coverBusy && <Spinner className="size-3.5" aria-hidden />}
                {cover.revision_id ? t("coloring.cover.regenerate") : t("coloring.cover.generate")}
              </Button>
            </div>
            {dirty && (
              <p className="text-muted-foreground text-xs">{t("coloring.cover.saveFirst")}</p>
            )}
          </FieldGroup>
        </CardContent>
      </Card>
      <RevisionImage
        revisionId={cover.revision_id}
        alt={t("coloring.cover.title")}
        className="aspect-[17/22] w-full border"
        fallback={t("coloring.cover.empty")}
        busy={coverBusy}
        busyLabel={ai.label("cover")}
      />
    </div>
  )
}

export function ExportWorkspace({
  publicationId,
  jobTypes,
  checklist,
  checklistError,
  issues = [],
  files,
  filesHint,
  specsTitle,
  specsDescription,
  specs,
  specsPending = false,
  specsError,
  exports,
  coverSection,
  preview,
}: {
  publicationId: string
  jobTypes: string[]
  checklist: ExportChecklistItem[]
  checklistError?: string | null
  issues?: string[]
  files: ReactNode
  filesHint?: string
  specsTitle: string
  specsDescription?: string
  specs: ExportSpecRow[]
  specsPending?: boolean
  specsError?: string | null
  exports: ExportFileItem[]
  coverSection?: ReactNode
  preview: BookPreviewConfig
}) {
  const { t } = useTranslation()
  const [lightboxOpen, setLightboxOpen] = useState(false)
  const bookRef = useRef<BookHandle>(null)

  useEffect(() => {
    if (!lightboxOpen) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setLightboxOpen(false)
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [lightboxOpen])

  return (
    <div className="flex flex-col gap-6">
      <InlineJobStatus publicationId={publicationId} types={jobTypes} />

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
                  disabled={preview.disabled}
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
              {checklistError && <p className="text-destructive text-xs">{checklistError}</p>}
              {issues.length > 0 && (
                <ul className="ml-5 list-disc text-destructive text-xs">
                  {issues.map((err) => (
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
              {files}
              {filesHint && <p className="text-muted-foreground text-xs">{filesHint}</p>}
            </CardContent>
          </Card>
        </div>

        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>{specsTitle}</CardTitle>
              {specsDescription && <CardDescription>{specsDescription}</CardDescription>}
            </CardHeader>
            <CardContent>
              {specsError ? (
                <p className="text-destructive text-sm">{specsError}</p>
              ) : specsPending && specs.length === 0 ? (
                <p className="text-muted-foreground text-sm">{t("common.loading")}</p>
              ) : (
                specs.length > 0 && (
                  <dl className="grid grid-cols-2 gap-2 text-sm">
                    {specs.map((row) => (
                      <div key={row.label} className="contents">
                        <dt className="text-muted-foreground">{row.label}</dt>
                        <dd>{row.value}</dd>
                      </div>
                    ))}
                  </dl>
                )
              )}
            </CardContent>
          </Card>

          <Card id="files" className="scroll-mt-24">
            <CardHeader>
              <CardTitle>{t("coloring.export.history")}</CardTitle>
            </CardHeader>
            <CardContent>
              {exports.length === 0 ? (
                <p className="text-muted-foreground text-sm">{t("coloring.export.none")}</p>
              ) : (
                <ItemGroup className="gap-2">
                  {exports.map((file) => (
                    <Item key={file.revision_id} variant="outline" size="sm">
                      <ItemContent>
                        <ItemTitle>{file.name}</ItemTitle>
                        <ItemDescription>
                          {file.created_at
                            ? `${dateFormat.format(new Date(file.created_at))} · `
                            : ""}
                          {formatBytes(file.byte_size)}
                        </ItemDescription>
                      </ItemContent>
                      <ItemActions>
                        <a
                          href={revisionUrl(file.revision_id)}
                          download={file.name}
                          target="_blank"
                          rel="noopener noreferrer"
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

      {coverSection}

      {lightboxOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={preview.title}
          className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
        >
          <div className="mb-3 flex w-full max-w-5xl items-center justify-between text-white">
            <div className="flex flex-col">
              <span className="font-heading font-medium text-sm">{preview.title}</span>
              <span className="text-white/70 text-xs">{t("coloring.export.lightboxDragHint")}</span>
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
            key={preview.bookKey ?? "book"}
            controlsRef={bookRef}
            cloth="#004f3e"
            foil="#f6f5ef"
            title={preview.title}
            author="Criabooks"
            series={preview.title}
            blurb={preview.blurb}
            runningHead={preview.title}
            coverImage={preview.coverImageUrl}
            paperClass="bg-white text-[#221e19]"
            pages={preview.pages}
            autoOpen
            closeOnOutsideClick={false}
            front={
              <div className="flex h-full flex-col items-center justify-between py-6 text-center">
                <div className="flex flex-1 flex-col items-center justify-center gap-4">
                  <h2 className="font-serif text-2xl text-[#221e19] leading-tight">
                    {preview.title}
                  </h2>
                  {preview.synopsis && (
                    <p className="max-w-xs text-[#6e6559] text-xs leading-relaxed">
                      {preview.synopsis}
                    </p>
                  )}
                </div>
                <BrandMark variant="vertical" className="h-10 w-auto opacity-90" />
              </div>
            }
            back={
              <div className="flex h-full flex-col items-center justify-between py-6 text-center">
                <div className="flex flex-1 flex-col items-center justify-center gap-3">
                  <p className="font-serif text-[#221e19] text-lg">{preview.title}</p>
                  <p className="max-w-xs text-[#6e6559] text-xs leading-relaxed">{preview.blurb}</p>
                </div>
                <BrandMark variant="horizontal" className="h-5 w-auto opacity-85" />
              </div>
            }
          >
            {preview.children}
          </Book>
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
            {preview.extraControls && (
              <>
                <span aria-hidden className="mx-1 h-4 w-px bg-white/25" />
                {preview.extraControls}
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
