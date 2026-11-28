import { SparklesIcon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"

import { AiBusyImage, AiBusyRegion } from "~/components/ai-busy"
import { ZoomButton } from "~/components/image-lightbox"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Spinner } from "~/components/ui/spinner"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
import { type AnchorDetailLevel, AnchorDetailPicker } from "~/features/guide/AnchorDetailPicker"
import { type Bible, BiblePanel } from "~/features/guide/BibleForm"
import { type GuideStep, GuideWizard } from "~/features/guide/GuideWizard"
import { useAiBusy } from "~/features/jobs/busy"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { ColoringBook, ColoringCharacter } from "~/lib/api/types"
import { cn } from "~/lib/utils"
import { FileButton, JobButton, RevisionImage, StatusBadge } from "../components"
import {
  layoutPresetUrl,
  useAddCharacter,
  useAnchorActions,
  useAnchorReferences,
  useDeleteCharacter,
  usePatchCharacter,
  useSetBible,
  useUploadCharacterReference,
} from "../queries"
import { OutlineStage } from "./OutlineStage"

export type ColoringGuideStep = "anchor" | "bible" | "cast" | "outline"

/** Progress of the four story-guide pages; each one unlocks the next. */
export function guideProgress(book: ColoringBook) {
  // A chosen reference is enough to move on: the anchor is drawn from it when first needed.
  const refs = book.anchor_references
  const hasRefs = refs.uploads.length > 0 || refs.presets.some((p) => p.selected)
  const anchor = Boolean(book.anchor_revision_id) || hasRefs
  const bible = Boolean(book.bible)
  const sheets = book.characters.filter((c) => c.sheet_revision_id).length
  const cast = book.characters.length > 0 && sheets === book.characters.length
  const outline = book.pages.some((p) => p.prompt.trim().length > 0)
  const steps: { key: ColoringGuideStep; done: boolean; unlocked: boolean }[] = [
    { key: "anchor", done: anchor, unlocked: true },
    { key: "bible", done: bible, unlocked: anchor },
    { key: "cast", done: cast, unlocked: anchor && bible },
    { key: "outline", done: outline, unlocked: outline || (anchor && bible && cast) },
  ]
  const current = steps.find((s) => !s.done)?.key ?? null
  return { steps, current, sheets, outline, complete: current === null }
}

/**
 * The story guide as a sequence of pages: anchor → concept and rules → cast → outline.
 * Each page is edited on its own; the author moves back and forth, and the AI generation
 * at the top fills every page that is still missing.
 */
export function IdentityStage({ book, onExit }: { book: ColoringBook; onExit?: () => void }) {
  const { t } = useTranslation()
  const setBible = useSetBible(book.id)
  const ai = useAiBusy(book.id)
  const progress = guideProgress(book)
  const steps: GuideStep<ColoringGuideStep>[] = progress.steps.map((s) => ({
    ...s,
    title: t(`coloring.guide.steps.${s.key}.title`),
    hint: t(`coloring.guide.steps.${s.key}.hint`),
    doneWhen: t(`coloring.guide.steps.${s.key}.doneWhen`),
  }))
  return (
    <GuideWizard
      steps={steps}
      onExit={onExit}
      status={
        <InlineJobStatus
          publicationId={book.id}
          types={["coloring.concept", "coloring.bible", "coloring.autopilot"]}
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
            return <OutlineStage book={book} />
        }
      }}
    />
  )
}

/** "Gerar com IA" for the whole guide; lives in the page header. */
export function GuideGenerateButton({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const progress = guideProgress(book)
  const hasArt = book.pages.some((p) => p.art_revision_id)
  const hint = !book.briefing_ready
    ? t("coloring.outline.needBriefing")
    : progress.complete && hasArt
      ? t("coloring.guide.generateHintArt")
      : t("coloring.guide.generateHint")
  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex" />}>
        <JobButton
          publicationId={book.id}
          job="concept"
          payload={{ redo: progress.complete, outline: true }}
          variant={progress.complete ? "outline" : "default"}
          disabled={!book.briefing_ready}
        >
          <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
          {progress.complete
            ? t("coloring.guide.generateAgain")
            : progress.steps.some((x) => x.done)
              ? t("coloring.guide.generateMissing")
              : t("coloring.guide.generate")}
        </JobButton>
      </TooltipTrigger>
      <TooltipContent className="max-w-xs">{hint}</TooltipContent>
    </Tooltip>
  )
}

function AnchorPanel({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const anchor = useAnchorActions(book.id)
  const ai = useAiBusy(book.id)
  const anchorBusy = ai.isBusy("anchor")
  const [detailLevel, setDetailLevel] = useState<AnchorDetailLevel>(book.anchor_detail_level)
  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-5 md:grid-cols-[minmax(0,14rem)_minmax(0,1fr)]">
        <RevisionImage
          revisionId={book.anchor_revision_id}
          alt={t("coloring.anchor.title")}
          className="aspect-[3/4] w-full border"
          fallback={t("coloring.anchor.empty")}
          busy={anchorBusy}
          busyLabel={ai.label("anchor")}
        />
        <div className="flex flex-col gap-3">
          <p className="text-muted-foreground text-xs">
            {t("coloring.anchor.preset", {
              preset: book.preset_name,
              layout: t(`coloring.layouts.${book.page_layout}`, book.page_layout),
            })}
          </p>
          <AnchorDetailPicker value={detailLevel} onChange={setDetailLevel} disabled={anchorBusy} />
          <InlineJobStatus publicationId={book.id} types={["coloring.anchor"]} />
          <div className="flex flex-wrap gap-2">
            <JobButton
              publicationId={book.id}
              job="anchor"
              payload={{ detail_level: detailLevel }}
              variant="default"
              busy={anchorBusy}
            >
              {book.anchor_revision_id
                ? t("coloring.anchor.regenerate")
                : t("coloring.anchor.generate")}
            </JobButton>
            <FileButton
              label={t("coloring.anchor.upload")}
              onFile={(file) => anchor.mutate({ kind: "upload", file })}
            />
            {book.anchor_revision_id && (
              <Button variant="ghost" size="sm" onClick={() => anchor.mutate({ kind: "clear" })}>
                {t("coloring.anchor.clear")}
              </Button>
            )}
          </div>
          <p className="text-muted-foreground text-xs">{t("coloring.anchor.uploadHint")}</p>
          {!book.anchor_revision_id &&
            (book.anchor_references.uploads.length > 0 ||
              book.anchor_references.presets.some((p) => p.selected)) && (
              <p className="text-ink-soft text-xs">{t("coloring.anchor.fromRefs")}</p>
            )}
        </div>
      </div>
      <AnchorReferences book={book} />
    </div>
  )
}

/** The images that guide the anchor: the category's sample pages and the author's own. */
function AnchorReferences({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const refs = useAnchorReferences(book.id)
  const { presets, uploads } = book.anchor_references
  const selected = presets.filter((p) => p.selected).map((p) => p.key)
  const total = selected.length + uploads.length
  const set = (nextPresets: string[], nextUploads: string[]) =>
    refs.mutate({ kind: "set", presets: nextPresets, uploads: nextUploads })
  const togglePreset = (key: string) =>
    set(selected.includes(key) ? selected.filter((k) => k !== key) : [...selected, key], uploads)

  return (
    <section className="flex flex-col gap-4 border-t pt-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex max-w-prose flex-col gap-1">
          <h3 className="font-heading font-semibold text-base">{t("coloring.anchor.refsTitle")}</h3>
          <p className="text-muted-foreground text-xs">
            {t("coloring.anchor.refsHint", { count: total, max: 6 })}
          </p>
        </div>
        <FileButton
          label={t("coloring.anchor.refsAdd")}
          disabled={refs.isPending}
          onFiles={(files) => refs.mutate({ kind: "add", files })}
        />
      </div>

      {uploads.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-xs uppercase tracking-widest">
            {t("coloring.anchor.refsMine")}
          </p>
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {uploads.map((rid) => (
              <li key={rid} className="flex flex-col gap-1.5">
                <RevisionImage
                  revisionId={rid}
                  alt={t("coloring.anchor.refsMine")}
                  className="aspect-[3/4] w-full border-2 border-deep"
                />
                <Button
                  type="button"
                  size="xs"
                  variant="ghost"
                  disabled={refs.isPending}
                  onClick={() =>
                    set(
                      selected,
                      uploads.filter((u) => u !== rid),
                    )
                  }
                >
                  {t("common.delete")}
                </Button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {presets.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-xs uppercase tracking-widest">
            {t("coloring.anchor.refsCategory")}
          </p>
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {presets.map((preset) => (
              <li key={preset.key} className="relative">
                <ZoomButton
                  src={layoutPresetUrl(preset.key)}
                  alt={preset.label}
                  className="absolute bottom-8 left-1.5 z-10"
                />
                <button
                  type="button"
                  aria-pressed={preset.selected}
                  disabled={refs.isPending}
                  onClick={() => togglePreset(preset.key)}
                  className={cn(
                    "group relative flex w-full flex-col gap-1.5 text-left outline-none focus-visible:ring-2 focus-visible:ring-ring/40",
                    !preset.selected && "opacity-60 hover:opacity-100",
                  )}
                >
                  <img
                    src={layoutPresetUrl(preset.key)}
                    alt={preset.label}
                    loading="lazy"
                    className={cn(
                      "aspect-[3/4] w-full border-2 bg-white object-contain transition-colors",
                      preset.selected ? "border-deep" : "border-transparent",
                    )}
                  />
                  {preset.selected && (
                    <span className="absolute top-1.5 right-1.5 inline-flex size-5 items-center justify-center rounded-full bg-deep text-on-deep">
                      <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.6} aria-hidden />
                    </span>
                  )}
                  <span className="truncate text-xs">{preset.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

function CastPanel({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const add = useAddCharacter(book.id)
  const ai = useAiBusy(book.id)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) return
    add.mutate(
      { name, description },
      {
        onSuccess: () => {
          setName("")
          setDescription("")
        },
      },
    )
  }
  const missingSheets = book.characters.filter((c) => !c.sheet_revision_id).length
  const castBusy = ai.isBusy("cast")
  const anyCharBusy = book.characters.some((c) => ai.isBusy(`character:${c.id}`))
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-end gap-3">
        {missingSheets > 0 && (
          <JobButton
            publicationId={book.id}
            job="concept"
            payload={{ redo: false }}
            variant="default"
            busy={castBusy || anyCharBusy}
          >
            {t("coloring.hub.identity.castAction")}
          </JobButton>
        )}
      </div>
      <InlineJobStatus publicationId={book.id} types={["coloring.sheet"]} />
      {book.characters.length === 0 ? (
        castBusy ? (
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
              <FieldLabel htmlFor="new-char-name">{t("coloring.cast.name")}</FieldLabel>
              <Input id="new-char-name" value={name} onChange={(e) => setName(e.target.value)} />
            </Field>
            <Field>
              <FieldLabel htmlFor="new-char-desc">{t("coloring.cast.description")}</FieldLabel>
              <Input
                id="new-char-desc"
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

function CharacterCard({ book, character }: { book: ColoringBook; character: ColoringCharacter }) {
  const { t } = useTranslation()
  const patch = usePatchCharacter(book.id)
  const remove = useDeleteCharacter(book.id)
  const upload = useUploadCharacterReference(book.id)
  const [description, setDescription] = useState(character.description)
  const dirty = description.trim() !== character.description
  const ai = useAiBusy(book.id)
  const target = `character:${character.id}`
  const busy = ai.isBusy(target) || character.sheet_status === "generating"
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
          <StatusBadge status={character.sheet_status} />
        )}
      </div>
      <RevisionImage
        revisionId={character.sheet_revision_id}
        alt={character.name}
        className="aspect-[3/2] w-full border"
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
        <JobButton
          publicationId={book.id}
          job="sheet"
          payload={{ character_id: character.id }}
          size="xs"
          variant="default"
          busy={busy}
        >
          {character.sheet_revision_id
            ? t("coloring.cast.redoSheet")
            : t("coloring.cast.makeSheet")}
        </JobButton>
        <FileButton
          label={t("coloring.cast.reference")}
          size="xs"
          onFile={(file) => upload.mutate({ characterId: character.id, file })}
        />
        <Button size="xs" variant="ghost" onClick={() => remove.mutate(character.id)}>
          {t("common.delete")}
        </Button>
      </div>
      {character.upload_revision_id && (
        <p className="text-muted-foreground text-xs">{t("coloring.cast.hasReference")}</p>
      )}
    </div>
  )
}
