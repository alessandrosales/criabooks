import { ArrowLeft01Icon, LockIcon, SparklesIcon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"

import { ZoomButton } from "~/components/image-lightbox"
import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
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

type Bible = {
  title?: string
  logline?: string
  summary?: string
  tone?: string
  moral?: string
  world_rules?: string[]
  characters?: BibleCharacter[]
  beats?: BibleBeat[]
  locked?: boolean
}

export type GuideStep = "anchor" | "bible" | "cast" | "outline"

const GUIDE_ORDER: GuideStep[] = ["anchor", "bible", "cast", "outline"]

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
  const steps: { key: GuideStep; done: boolean; unlocked: boolean }[] = [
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
  const progress = guideProgress(book)
  const [step, setStep] = useState<GuideStep>(() => {
    const first = progress.steps.find((s) => !s.done)?.key ?? "anchor"
    return first
  })
  const index = GUIDE_ORDER.indexOf(step)
  const current = progress.steps[index]
  const prev = GUIDE_ORDER[index - 1]
  const next = GUIDE_ORDER[index + 1]
  const nextStep = next ? progress.steps[index + 1] : undefined

  const go = (target: GuideStep) => {
    setStep(target)
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  return (
    <div className="flex flex-col gap-6">
      <nav aria-label={t("coloring.guide.stepsLabel")}>
        <ol className="grid gap-2 sm:grid-cols-4">
          {progress.steps.map((s, i) => {
            const active = s.key === step
            return (
              <li key={s.key}>
                <button
                  type="button"
                  disabled={!s.unlocked}
                  aria-current={active ? "step" : undefined}
                  onClick={() => go(s.key)}
                  className={cn(
                    "flex w-full items-center gap-3 border p-3 text-left transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/40 disabled:cursor-not-allowed",
                    active
                      ? "border-deep bg-mint-soft/40"
                      : "bg-surface hover:border-ink/30 disabled:opacity-55 disabled:hover:border-border",
                  )}
                >
                  <StepDot index={i + 1} done={s.done} locked={!s.unlocked} />
                  <span className="flex min-w-0 flex-col">
                    <span className="truncate font-semibold text-sm">
                      {t(`coloring.guide.steps.${s.key}.title`)}
                    </span>
                    <span className="text-muted-foreground text-xs">
                      {s.done
                        ? t("coloring.hub.has")
                        : s.unlocked
                          ? t("coloring.status.pending")
                          : t("coloring.guide.locked")}
                    </span>
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      </nav>

      <InlineJobStatus
        publicationId={book.id}
        types={["coloring.concept", "coloring.bible", "coloring.autopilot"]}
      />

      <section className="flex flex-col gap-5">
        <header className="flex flex-col gap-1">
          <p className="text-muted-foreground text-xs uppercase tracking-widest">
            {t("coloring.guide.stepOf", { index: index + 1, total: GUIDE_ORDER.length })}
          </p>
          <h2 className="font-heading font-semibold text-2xl tracking-[-0.02em] text-ink">
            {t(`coloring.guide.steps.${step}.title`)}
          </h2>
          <p className="max-w-2xl text-ink-soft text-sm">
            {t(`coloring.guide.steps.${step}.hint`)}
          </p>
        </header>
        {step === "anchor" && <AnchorPanel book={book} />}
        {step === "bible" && <BiblePanel book={book} />}
        {step === "cast" && <CastPanel book={book} />}
        {step === "outline" && <OutlineStage book={book} />}
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t pt-5">
        {prev ? (
          <Button type="button" variant="ghost" onClick={() => go(prev)}>
            <HugeiconsIcon icon={ArrowLeft01Icon} size={16} strokeWidth={2} aria-hidden />
            {t("coloring.guide.prev", { step: t(`coloring.guide.steps.${prev}.title`) })}
          </Button>
        ) : onExit ? (
          <Button type="button" variant="ghost" onClick={onExit}>
            <HugeiconsIcon icon={ArrowLeft01Icon} size={16} strokeWidth={2} aria-hidden />
            {t("coloring.guide.backToHub")}
          </Button>
        ) : (
          <span />
        )}
        <div className="flex flex-wrap items-center gap-3">
          {!current?.done && (
            <span className="text-muted-foreground text-xs">
              {t(`coloring.guide.steps.${step}.doneWhen`)}
            </span>
          )}
          {next ? (
            <Button
              type="button"
              disabled={!current?.done && !nextStep?.unlocked}
              onClick={() => go(next)}
            >
              {t("coloring.guide.next", { step: t(`coloring.guide.steps.${next}.title`) })}
              <Arrow />
            </Button>
          ) : (
            onExit && (
              <Button type="button" disabled={!progress.complete} onClick={onExit}>
                {t("coloring.guide.finish")}
                <Arrow />
              </Button>
            )
          )}
        </div>
      </footer>
    </div>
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

function StepDot({ index, done, locked }: { index: number; done: boolean; locked: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex size-7 shrink-0 items-center justify-center rounded-full font-semibold text-xs tabular",
        done
          ? "bg-deep text-on-deep"
          : locked
            ? "bg-muted text-muted-foreground"
            : "border bg-surface text-ink",
      )}
    >
      {done ? (
        <HugeiconsIcon icon={Tick02Icon} size={14} strokeWidth={2.4} aria-hidden />
      ) : locked ? (
        <HugeiconsIcon icon={LockIcon} size={13} strokeWidth={2} aria-hidden />
      ) : (
        index
      )}
    </span>
  )
}

function AnchorPanel({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const anchor = useAnchorActions(book.id)
  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-5 md:grid-cols-[minmax(0,14rem)_minmax(0,1fr)]">
        <RevisionImage
          revisionId={book.anchor_revision_id}
          alt={t("coloring.anchor.title")}
          className="aspect-[3/4] w-full border"
          fallback={t("coloring.anchor.empty")}
        />
        <div className="flex flex-col gap-3">
          <p className="text-muted-foreground text-xs">
            {t("coloring.anchor.preset", {
              preset: book.preset_name,
              layout: t(`coloring.layouts.${book.page_layout}`, book.page_layout),
            })}
          </p>
          <InlineJobStatus publicationId={book.id} types={["coloring.anchor"]} />
          <div className="flex flex-wrap gap-2">
            <JobButton publicationId={book.id} job="anchor" variant="default">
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

function BiblePanel({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const bible = book.bible as Bible | null
  const [editing, setEditing] = useState(false)
  return (
    <div className="flex flex-col gap-4">
      {!bible && !editing ? (
        <div className="flex flex-col items-start gap-3">
          <p className="text-muted-foreground">{t("coloring.bible.empty")}</p>
          <Button size="sm" variant="outline" onClick={() => setEditing(true)}>
            {t("coloring.bible.fillManually")}
          </Button>
        </div>
      ) : (
        <BibleForm
          key={JSON.stringify(bible ?? {})}
          book={book}
          bible={bible ?? {}}
          onCancel={bible ? undefined : () => setEditing(false)}
        />
      )}
    </div>
  )
}

type BibleCharacter = { name: string; role?: string; look?: string; personality?: string }
type BibleBeat = { label: string; summary: string; pages?: string }

function BibleForm({
  book,
  bible,
  onCancel,
}: {
  book: ColoringBook
  bible: Bible
  onCancel?: () => void
}) {
  const { t } = useTranslation()
  const setBible = useSetBible(book.id)
  const [logline, setLogline] = useState(bible.logline ?? "")
  const [summary, setSummary] = useState(bible.summary ?? "")
  const [tone, setTone] = useState(bible.tone ?? "")
  const [moral, setMoral] = useState(bible.moral ?? "")
  const [rules, setRules] = useState<string[]>(bible.world_rules ?? [])
  const [beats, setBeats] = useState<BibleBeat[]>(bible.beats ?? [])
  const locked = Boolean(bible.locked)

  const draft = {
    ...bible,
    logline: logline.trim(),
    summary: summary.trim(),
    tone: tone.trim(),
    moral: moral.trim(),
    world_rules: rules.map((r) => r.trim()).filter(Boolean),
    beats: beats.filter((b) => b.label.trim() || b.summary.trim()),
  }
  const save = (extra: Partial<Bible> = {}) => setBible.mutate({ ...draft, ...extra })

  const setAt = <T,>(list: T[], index: number, value: T) =>
    list.map((item, i) => (i === index ? value : item))
  const without = <T,>(list: T[], index: number) => list.filter((_, i) => i !== index)

  return (
    <form
      className="flex flex-col gap-6"
      onSubmit={(event) => {
        event.preventDefault()
        save()
      }}
    >
      <FieldGroup>
        <div className="flex flex-wrap items-center gap-2">
          {locked && <Badge>{t("coloring.bible.locked")}</Badge>}
        </div>
        <Field>
          <FieldLabel htmlFor="bible-logline">{t("coloring.bible.fields.logline")}</FieldLabel>
          <FieldDescription>{t("coloring.bible.fields.loglineHint")}</FieldDescription>
          <Textarea
            id="bible-logline"
            rows={2}
            value={logline}
            onChange={(e) => setLogline(e.target.value)}
          />
        </Field>
        <Field>
          <FieldLabel htmlFor="bible-summary">{t("coloring.bible.fields.summary")}</FieldLabel>
          <Textarea
            id="bible-summary"
            rows={4}
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
          />
        </Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field>
            <FieldLabel htmlFor="bible-tone">{t("coloring.bible.tone")}</FieldLabel>
            <Input id="bible-tone" value={tone} onChange={(e) => setTone(e.target.value)} />
          </Field>
          <Field>
            <FieldLabel htmlFor="bible-moral">{t("coloring.bible.moral")}</FieldLabel>
            <Input id="bible-moral" value={moral} onChange={(e) => setMoral(e.target.value)} />
          </Field>
        </div>
      </FieldGroup>

      <fieldset className="flex flex-col gap-3">
        <legend className="mb-2 font-semibold text-xs uppercase tracking-widest">
          {t("coloring.bible.world")}
        </legend>
        {rules.map((rule, i) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: rows have no identity of their own
          <div key={i} className="flex items-center gap-2">
            <Input
              aria-label={t("coloring.bible.fields.rule", { index: i + 1 })}
              value={rule}
              onChange={(e) => setRules(setAt(rules, i, e.target.value))}
            />
            <Button
              type="button"
              size="xs"
              variant="ghost"
              onClick={() => setRules(without(rules, i))}
            >
              {t("common.delete")}
            </Button>
          </div>
        ))}
        <Button
          type="button"
          size="xs"
          variant="outline"
          className="w-fit"
          onClick={() => setRules([...rules, ""])}
        >
          {t("coloring.bible.addRule")}
        </Button>
      </fieldset>

      <fieldset className="flex flex-col gap-3">
        <legend className="mb-2 font-semibold text-xs uppercase tracking-widest">
          {t("coloring.bible.beats")}
        </legend>
        {beats.map((b, i) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: rows have no identity of their own
          <div key={i} className="grid gap-3 border p-3 sm:grid-cols-[minmax(0,1fr)_8rem]">
            <Field>
              <FieldLabel htmlFor={`bible-b-label-${i}`}>
                {t("coloring.bible.fields.beatLabel")}
              </FieldLabel>
              <Input
                id={`bible-b-label-${i}`}
                value={b.label}
                onChange={(e) => setBeats(setAt(beats, i, { ...b, label: e.target.value }))}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor={`bible-b-pages-${i}`}>
                {t("coloring.bible.fields.beatPages")}
              </FieldLabel>
              <Input
                id={`bible-b-pages-${i}`}
                value={b.pages ?? ""}
                onChange={(e) => setBeats(setAt(beats, i, { ...b, pages: e.target.value }))}
              />
            </Field>
            <Field className="sm:col-span-2">
              <FieldLabel htmlFor={`bible-b-summary-${i}`}>
                {t("coloring.bible.fields.beatSummary")}
              </FieldLabel>
              <Textarea
                id={`bible-b-summary-${i}`}
                rows={2}
                value={b.summary}
                onChange={(e) => setBeats(setAt(beats, i, { ...b, summary: e.target.value }))}
              />
            </Field>
            <Button
              type="button"
              size="xs"
              variant="ghost"
              className="w-fit"
              onClick={() => setBeats(without(beats, i))}
            >
              {t("common.delete")}
            </Button>
          </div>
        ))}
        <Button
          type="button"
          size="xs"
          variant="outline"
          className="w-fit"
          onClick={() => setBeats([...beats, { label: "", summary: "", pages: "" }])}
        >
          {t("coloring.bible.addBeat")}
        </Button>
      </fieldset>

      <div className="flex flex-wrap gap-2 border-t pt-4">
        <Button type="submit" size="sm" disabled={setBible.isPending}>
          {setBible.isPending ? t("common.saving") : t("common.save")}
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={setBible.isPending}
          onClick={() => save({ locked: !locked })}
        >
          {locked ? t("coloring.bible.unlock") : t("coloring.bible.saveAndLock")}
        </Button>
        {onCancel ? (
          <Button type="button" size="sm" variant="ghost" onClick={onCancel}>
            {t("common.cancel")}
          </Button>
        ) : (
          <Button type="button" size="sm" variant="ghost" onClick={() => setBible.mutate(null)}>
            {t("coloring.bible.clear")}
          </Button>
        )}
      </div>
      <p className="text-muted-foreground text-xs">{t("coloring.bible.lockHint")}</p>
    </form>
  )
}
function CastPanel({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const add = useAddCharacter(book.id)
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
  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-end gap-3">
        {missingSheets > 0 && (
          <JobButton
            publicationId={book.id}
            job="concept"
            payload={{ redo: false }}
            variant="default"
          >
            {t("coloring.hub.identity.castAction")}
          </JobButton>
        )}
      </div>
      <InlineJobStatus publicationId={book.id} types={["coloring.sheet"]} />
      {book.characters.length === 0 ? (
        <p className="text-muted-foreground text-sm">{t("coloring.cast.empty")}</p>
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
  return (
    <div className="flex h-full flex-col gap-3 border p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">{character.name}</span>
        <StatusBadge status={character.sheet_status} />
      </div>
      <RevisionImage
        revisionId={character.sheet_revision_id}
        alt={character.name}
        className="aspect-[3/2] w-full border"
        fallback={t("coloring.cast.noSheet")}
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
