import { SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, type ReactNode, useCallback, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { AiBusyImage, AiBusyRegion } from "~/components/ai-busy"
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
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Spinner } from "~/components/ui/spinner"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
import { FileButton, RevisionImage, StatusBadge } from "~/features/coloring/components"
import { type AnchorDetailLevel, AnchorDetailPicker } from "~/features/guide/AnchorDetailPicker"
import { AnchorReferencesSection } from "~/features/guide/AnchorReferencesSection"
import { type Bible, BiblePanel } from "~/features/guide/BibleForm"
import { type GuideStep, GuideWizard, guideState } from "~/features/guide/GuideWizard"
import { useKindJobLabels, useKindText } from "~/features/guide/kindText"
import {
  escapeHtml,
  OutlineModeToggle,
  type OutlineViewMode,
  RichScriptEditor,
} from "~/features/guide/ScriptEditor"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { ComicBook, ComicPage } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import {
  type ComicJob,
  type ComicOutlineDraft,
  comicPresetUrl,
  useAddComicCharacter,
  useAddComicPage,
  useComicAnchor,
  useComicAnchorReferences,
  useDeleteComicCharacter,
  useDeleteComicPage,
  usePatchComicCharacter,
  useSaveComicOutline,
  useSetComicBible,
  useStartComicJob,
  useUpdateComicPage,
} from "./queries"

export type ComicGuideKey = "anchor" | "bible" | "cast" | "outline"

const GUIDE_JOBS = ["concept", "bible", "script", "anchor", "sheet"]

/** Guide job names as this Kind calls them ("Âncora visual do mangá"). */
export function useComicJobLabels(book: ComicBook) {
  return useKindJobLabels("comics", book.kind, GUIDE_JOBS)
}

/** Progress of the comic's story guide: anchor → concept and rules → cast → script. */
export function useComicGuideSteps(book: ComicBook): GuideStep<ComicGuideKey>[] {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const anchor = Boolean(book.anchor_revision_id)
  const bible = Boolean(book.bible)
  const sheets = book.characters.filter((c) => c.sheet_revision_id).length
  const cast = book.characters.length > 0 && sheets === book.characters.length
  const outline = book.pages.length > 0
  const step = (key: ComicGuideKey, done: boolean, unlocked: boolean, extra?: string) => ({
    key,
    done,
    unlocked,
    extra,
    title: kt(`${key}.title`),
    hint: kt(`${key}.hint`, { unit: book.unit_label }),
    doneWhen: kt(`${key}.doneWhen`),
  })
  return [
    step("anchor", anchor, true),
    step("bible", bible, anchor),
    step(
      "cast",
      cast,
      anchor && bible,
      book.characters.length
        ? t("coloring.hub.castCount", { count: book.characters.length, sheets })
        : undefined,
    ),
    step(
      "outline",
      outline,
      outline || (anchor && bible && cast),
      outline ? t("common.pages", { count: book.pages.length }) : undefined,
    ),
  ]
}

export function ComicJobButton({
  book,
  job,
  payload,
  children,
  variant = "outline",
  size = "sm",
  disabled,
  busy,
  onStarted,
}: {
  book: ComicBook
  job: ComicJob
  payload?: Record<string, unknown>
  children: ReactNode
  variant?: "default" | "outline" | "ghost"
  size?: "xs" | "sm" | "default"
  disabled?: boolean
  /** The AI is already producing what this button asks for. */
  busy?: boolean
  onStarted?: () => void
}) {
  const start = useStartComicJob(book.id)
  const working = busy || start.isPending
  return (
    <Button
      variant={variant}
      size={size}
      disabled={disabled || working}
      aria-busy={working || undefined}
      onClick={() => start.mutate({ job, payload }, { onSuccess: () => onStarted?.() })}
    >
      {working && <Spinner className="size-3.5" aria-hidden />}
      {children}
    </Button>
  )
}

/** "Gerar com IA" for the whole guide; lives in the page header. */
export function ComicGuideGenerateButton({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const steps = useComicGuideSteps(book)
  const { complete, done } = guideState(steps)
  const hasArt = book.pages.some((p) => p.art_revision_id)
  const hint = !book.briefing_ready
    ? t("guide.needBriefing")
    : complete && hasArt
      ? kt("generateHintArt")
      : kt("generateHint")
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex" />}>
        <ComicJobButton
          book={book}
          job="concept"
          payload={{ redo: complete, outline: true }}
          variant={complete ? "outline" : "default"}
          disabled={!book.briefing_ready}
        >
          <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
          {complete
            ? t("guide.generateAgain")
            : done > 0
              ? t("guide.generateMissing")
              : t("guide.generate")}
        </ComicJobButton>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">{hint}</TooltipContent>
    </Tooltip>
  )
}

export function ComicGuide({
  book,
  onExit,
  onEditPage,
}: {
  book: ComicBook
  onExit: () => void
  onEditPage: (page: ComicPage) => void
}) {
  const steps = useComicGuideSteps(book)
  const setBible = useSetComicBible(book.id)
  const labels = useComicJobLabels(book)
  const ai = useAiBusy(book.id)
  return (
    <GuideWizard
      steps={steps}
      onExit={onExit}
      status={
        <InlineJobStatus
          publicationId={book.id}
          types={["comics.concept", "comics.bible", "comics.script"]}
          labels={labels}
        />
      }
      render={(key) => {
        switch (key) {
          case "anchor":
            return <AnchorPanel book={book} />
          case "bible":
            return (
              <AiBusyRegion busy={ai.isBusy("bible")} label={ai.label("bible")}>
                <BiblePanel
                  bible={book.bible as Bible | null}
                  saving={setBible.isPending}
                  onSave={(bible) => setBible.mutate(bible)}
                />
              </AiBusyRegion>
            )
          case "cast":
            return <CastPanel book={book} />
          case "outline":
            return <OutlinePanel book={book} onEditPage={onEditPage} />
        }
      }}
    />
  )
}

function AnchorPanel({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const anchor = useComicAnchor(book.id)
  const refs = useComicAnchorReferences(book.id)
  const labels = useComicJobLabels(book)
  const ai = useAiBusy(book.id)
  const anchorBusy = ai.isBusy("anchor")
  const [detailLevel, setDetailLevel] = useState<AnchorDetailLevel>(book.anchor_detail_level)
  const { presets, uploads } = book.anchor_references
  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-5 md:grid-cols-[minmax(0,16rem)_minmax(0,1fr)]">
        <RevisionImage
          revisionId={book.anchor_revision_id}
          alt={t("coloring.anchor.title")}
          className="aspect-square w-full border"
          fallback={t("coloring.anchor.empty")}
          busy={anchorBusy}
          busyLabel={ai.label("anchor")}
        />
        <div className="flex flex-col gap-3">
          <p className="text-muted-foreground text-xs">
            {kt("anchorInfo", {
              direction: book.reading_direction.toUpperCase(),
              color: book.screentone ? kt("bw") : kt("color"),
            })}
          </p>
          <AnchorDetailPicker value={detailLevel} onChange={setDetailLevel} disabled={anchorBusy} />
          <InlineJobStatus publicationId={book.id} types={["comics.anchor"]} labels={labels} />
          <div className="flex flex-wrap gap-2">
            <ComicJobButton
              book={book}
              job="anchor"
              payload={{ detail_level: detailLevel }}
              variant="default"
              busy={anchorBusy}
            >
              {book.anchor_revision_id
                ? t("coloring.anchor.regenerate")
                : t("coloring.anchor.generate")}
            </ComicJobButton>
            <FileButton
              label={t("coloring.anchor.upload")}
              disabled={anchor.isPending}
              onFile={(file) => anchor.mutate({ kind: "upload", file })}
            />
            {book.anchor_revision_id && (
              <Button variant="ghost" size="sm" onClick={() => anchor.mutate({ kind: "clear" })}>
                {t("coloring.anchor.clear")}
              </Button>
            )}
          </div>
          <p className="text-muted-foreground text-xs">{t("coloring.anchor.uploadHint")}</p>
        </div>
      </div>
      <AnchorReferencesSection
        presets={presets}
        uploads={uploads}
        presetUrl={comicPresetUrl}
        pending={refs.isPending}
        onSet={(nextPresets, nextUploads) =>
          refs.mutate({ kind: "set", presets: nextPresets, uploads: nextUploads })
        }
        onAdd={(files) => refs.mutate({ kind: "add", files })}
      />
    </div>
  )
}

function CastPanel({ book }: { book: ComicBook }) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const add = useAddComicCharacter(book.id)
  const labels = useComicJobLabels(book)
  const ai = useAiBusy(book.id)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const missingSheets = book.characters.filter((c) => !c.sheet_revision_id).length
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) return
    add.mutate(
      { name: name.trim(), description: description.trim() },
      {
        onSuccess: () => {
          setName("")
          setDescription("")
        },
      },
    )
  }
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-end gap-2">
        {book.bible && (
          <ComicJobButton
            book={book}
            job="concept"
            payload={{ redo: false, outline: false }}
            busy={ai.isBusy("cast") || book.characters.some((c) => ai.isBusy(`character:${c.id}`))}
          >
            {missingSheets > 0 || book.characters.length === 0
              ? kt("castFromGuide")
              : kt("castSync")}
          </ComicJobButton>
        )}
      </div>
      <InlineJobStatus publicationId={book.id} types={["comics.sheet"]} labels={labels} />
      {book.characters.length === 0 ? (
        ai.isBusy("cast") ? (
          <AiBusyImage className="h-40 border" label={ai.label("cast")} />
        ) : (
          <p className="text-muted-foreground text-sm">{t("coloring.cast.empty")}</p>
        )
      ) : (
        <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {book.characters.map((c) => (
            <li key={c.id}>
              <CharacterCard book={book} character={c} />
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={submit} className="border-t pt-4">
        <FieldGroup>
          <div className="grid gap-4 md:grid-cols-[16rem_minmax(0,1fr)_auto] md:items-end">
            <Field>
              <FieldLabel htmlFor="comic-char-name">{t("coloring.cast.name")}</FieldLabel>
              <Input id="comic-char-name" value={name} onChange={(e) => setName(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel htmlFor="comic-char-desc">{t("coloring.cast.description")}</FieldLabel>
              <Input
                id="comic-char-desc"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </Field>
            <Button type="submit" disabled={add.isPending || !name.trim()}>
              {t("coloring.cast.add")}
            </Button>
          </div>
        </FieldGroup>
      </form>
    </div>
  )
}

function CharacterCard({
  book,
  character,
}: {
  book: ComicBook
  character: ComicBook["characters"][number]
}) {
  const { t } = useTranslation()
  const patch = usePatchComicCharacter(book.id)
  const remove = useDeleteComicCharacter(book.id)
  const [description, setDescription] = useState(character.description)
  const dirty = description.trim() !== character.description
  const ai = useAiBusy(book.id)
  const target = `character:${character.id}`
  const busy = ai.isBusy(target)
  return (
    <div className={cn("flex h-full flex-col gap-3 border p-4", busy && "border-mint-deep")}>
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">{character.name}</span>
        {busy ? (
          <Badge variant="secondary" className="gap-1.5">
            <Spinner className="size-3" aria-hidden />
            {t("coloring.status.generating")}
          </Badge>
        ) : (
          <Badge variant={character.sheet_revision_id ? "default" : "outline"}>
            {t(`coloring.status.${character.sheet_status}`, character.sheet_status)}
          </Badge>
        )}
      </div>
      <RevisionImage
        revisionId={character.sheet_revision_id}
        alt={character.name}
        className="aspect-square w-full border"
        fallback={t("coloring.cast.noSheet")}
        busy={busy}
        busyLabel={ai.label(target)}
      />
      {character.error && <p className="text-destructive text-xs">{character.error}</p>}
      <Textarea
        value={description}
        rows={3}
        onChange={(e) => setDescription(e.target.value)}
        aria-label={t("coloring.cast.description")}
      />
      <div className="mt-auto flex flex-wrap items-center gap-2">
        {dirty && (
          <Button
            size="xs"
            onClick={() => patch.mutate({ characterId: character.id, description })}
          >
            {t("common.save")}
          </Button>
        )}
        <ComicJobButton
          book={book}
          job="sheet"
          payload={{ character_id: character.id }}
          size="xs"
          variant="default"
          busy={busy}
        >
          {character.sheet_revision_id
            ? t("coloring.cast.redoSheet")
            : t("coloring.cast.makeSheet")}
        </ComicJobButton>
        <Button size="xs" variant="ghost" onClick={() => remove.mutate(character.id)}>
          {t("common.delete")}
        </Button>
      </div>
    </div>
  )
}

type ComicPanelLike = {
  prompt?: string
  sfx?: string
  balloons?: { text?: string; style?: string }[]
}

function comicPagesToHtml(pages: ComicPage[]): string {
  if (pages.length === 0) return ""
  return pages
    .map((page) => {
      const heading = escapeHtml(page.title.trim() || `Página ${page.index}`)
      const parts = [`<h2>${heading}</h2>`]
      for (const raw of page.panels as ComicPanelLike[]) {
        const prompt = (raw.prompt ?? "").trim()
        if (prompt) parts.push(`<p>${escapeHtml(prompt)}</p>`)
        for (const balloon of raw.balloons ?? []) {
          const text = (balloon.text ?? "").trim()
          if (text) parts.push(`<blockquote><p>${escapeHtml(text)}</p></blockquote>`)
        }
      }
      return parts.join("")
    })
    .join("")
}

function htmlToComicPages(html: string, existing: ComicPage[]): ComicOutlineDraft[] {
  if (typeof DOMParser === "undefined") return []
  const doc = new DOMParser().parseFromString(html, "text/html")
  const nodes = Array.from(doc.body.children)
  const hasHeadings = nodes.some((el) => /^H[1-3]$/.test(el.tagName))

  if (!hasHeadings) {
    const out: ComicOutlineDraft[] = []
    for (const el of nodes) {
      const text = (el.textContent ?? "").trim()
      if (!text) continue
      out.push({
        title: `Página ${out.length + 1}`,
        panels: [{ prompt: text, sfx: "", balloons: [] }],
      })
    }
    return out
  }

  const drafts: { title: string; panels: { prompt: string; balloons: string[] }[] }[] = []
  let current: { title: string; panels: { prompt: string; balloons: string[] }[] } | null = null

  const flush = () => {
    if (!current) return
    if (!current.title && current.panels.length === 0) return
    drafts.push({
      title: current.title || `Página ${drafts.length + 1}`,
      panels: current.panels,
    })
  }

  for (const el of nodes) {
    const text = (el.textContent ?? "").trim()
    if (/^H[1-3]$/.test(el.tagName)) {
      flush()
      current = { title: text, panels: [] }
      continue
    }
    if (!text) continue
    if (!current) current = { title: `Página ${drafts.length + 1}`, panels: [] }
    if (el.tagName === "BLOCKQUOTE") {
      const last = current.panels[current.panels.length - 1]
      if (last) last.balloons.push(text)
      else current.panels.push({ prompt: "", balloons: [text] })
    } else if (el.tagName === "UL" || el.tagName === "OL") {
      for (const li of Array.from(el.querySelectorAll("li"))) {
        const item = (li.textContent ?? "").trim()
        if (item) current.panels.push({ prompt: item, balloons: [] })
      }
    } else {
      current.panels.push({ prompt: text, balloons: [] })
    }
  }
  flush()

  return drafts.map((draft, pageIdx) => {
    const prevPanels = (existing[pageIdx]?.panels ?? []) as ComicPanelLike[]
    return {
      title: draft.title,
      panels: draft.panels.map((p, panelIdx) => {
        const prev = prevPanels[panelIdx]
        return {
          ...(prev ?? {}),
          prompt: p.prompt,
          sfx: prev?.sfx ?? "",
          balloons: p.balloons.map((text, bIdx) => ({
            text,
            style: prev?.balloons?.[bIdx]?.style ?? "speech",
          })),
        }
      }),
    }
  })
}

function OutlinePanel({
  book,
  onEditPage,
}: {
  book: ComicBook
  onEditPage: (page: ComicPage) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const addPage = useAddComicPage(book.id)
  const saveOutline = useSaveComicOutline(book.id)
  const hasArt = book.pages.some((p) => p.art_revision_id)
  const ai = useAiBusy(book.id)
  const outlineBusy = ai.isBusy("outline")
  const [mode, setMode] = useState<OutlineViewMode>("editor")
  const initialHtml = useMemo(() => comicPagesToHtml(book.pages), [book.pages])
  const countItems = useCallback(
    (html: string) => htmlToComicPages(html, book.pages).length,
    [book.pages],
  )

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <OutlineModeToggle mode={mode} onChange={setMode} />

        <div className="flex flex-wrap items-center gap-2">
          <ComicJobButton
            book={book}
            job="script"
            payload={{ use_llm: true }}
            variant="outline"
            disabled={!book.briefing_ready || hasArt}
            busy={outlineBusy}
          >
            <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
            {book.pages.length > 0
              ? t("coloring.outline.rewriteAi")
              : t("coloring.outline.writeAi")}
          </ComicJobButton>
          {mode === "cards" && (
            <Button
              size="sm"
              variant="outline"
              disabled={addPage.isPending}
              onClick={() => addPage.mutate({})}
            >
              {t("coloring.outline.addPage")}
            </Button>
          )}
        </div>
      </div>

      {!book.briefing_ready && (
        <p className="text-muted-foreground text-sm">{t("coloring.outline.needBriefing")}</p>
      )}
      {hasArt && <p className="text-muted-foreground text-xs">{kt("outlineLocked")}</p>}

      {mode === "editor" ? (
        <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
          <RichScriptEditor
            initialHtml={initialHtml}
            countItems={countItems}
            countLabel={(count) => t("common.pages", { count })}
            saving={saveOutline.isPending}
            onSave={async (html) => {
              const next = htmlToComicPages(html, book.pages)
              await saveOutline.mutateAsync({ existing: book.pages, next })
              toast.success(t("coloring.outline.saved", { count: next.length }))
            }}
          />
        </AiBusyRegion>
      ) : book.pages.length === 0 && outlineBusy ? (
        <AiBusyImage className="h-48 border" label={ai.label("outline")} />
      ) : (
        <AiBusyRegion busy={outlineBusy} label={ai.label("outline")}>
          <ol id="script" className="grid scroll-mt-24 gap-4 xl:grid-cols-2">
            {book.pages.map((page) => (
              <li key={page.id}>
                <ComicOutlineCard book={book} page={page} onEditPage={onEditPage} />
              </li>
            ))}
          </ol>
        </AiBusyRegion>
      )}
    </div>
  )
}

function ComicOutlineCard({
  book,
  page,
  onEditPage,
}: {
  book: ComicBook
  page: ComicPage
  onEditPage: (page: ComicPage) => void
}) {
  const { t } = useTranslation()
  const kt = useKindText("comics", book.kind)
  const update = useUpdateComicPage(book.id)
  const delPage = useDeleteComicPage(book.id)
  const [title, setTitle] = useState(page.title)
  const dirty = title !== page.title
  const panels = page.panels as ComicPanelLike[]
  const preview = panels.slice(0, 4).map((panel, i) => ({
    key: `${page.id}-p${i + 1}`,
    num: i + 1,
    prompt: panel.prompt,
  }))
  return (
    <Card size="sm" className="h-full">
      <CardHeader>
        <CardTitle>{t("coloring.outline.page", { index: page.index })}</CardTitle>
        <CardDescription>{kt("panels", { count: panels.length })}</CardDescription>
        <CardAction>
          <StatusBadge status={page.status} />
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <Field>
          <FieldLabel htmlFor={`ct-${page.id}`}>{t("coloring.outline.pageTitle")}</FieldLabel>
          <Input id={`ct-${page.id}`} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        {preview.length > 0 && (
          <ol className="flex flex-col gap-1.5 text-muted-foreground text-xs">
            {preview.map((item) => (
              <li key={item.key} className="line-clamp-2">
                <span className="font-medium text-ink">{item.num}.</span> {item.prompt}
              </li>
            ))}
            {panels.length > 4 && (
              <li className="text-muted-foreground/80">+{panels.length - 4}…</li>
            )}
          </ol>
        )}
        <div className="mt-auto flex flex-wrap gap-2">
          {dirty && (
            <Button
              size="xs"
              disabled={update.isPending}
              onClick={() => update.mutate({ pageId: page.id, body: { title } })}
            >
              {t("common.save")}
            </Button>
          )}
          <Button size="xs" variant="outline" onClick={() => onEditPage(page)}>
            {t("coloring.pages.script")}
          </Button>
          <Button size="xs" variant="ghost" onClick={() => delPage.mutate(page.id)}>
            {t("common.delete")}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
