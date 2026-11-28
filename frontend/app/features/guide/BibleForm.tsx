import { useState } from "react"
import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Textarea } from "~/components/ui/textarea"

export type BibleCharacter = { name: string; role?: string; look?: string; personality?: string }
export type BibleBeat = { label: string; summary: string; pages?: string }

/** "Conceito e regras": the guide document every Kind stores as its identity bible. */
export type Bible = {
  title?: string
  logline?: string
  summary?: string
  tone?: string
  moral?: string
  world_rules?: string[]
  characters?: BibleCharacter[]
  beats?: BibleBeat[]
  locked?: boolean
  [extra: string]: unknown
}

/** Labels that change by Kind (e.g. puzzles plan themed blocks instead of story beats). */
export type BibleLabels = {
  logline?: string
  loglineHint?: string
  rules?: string
  beats?: string
  beatLabel?: string
  beatPages?: string
  addBeat?: string
  showMoral?: boolean
}

/** Empty state + form; the Kind passes how to save (each studio has its own endpoint). */
export function BiblePanel({
  bible,
  onSave,
  saving,
  labels,
}: {
  bible: Bible | null
  onSave: (bible: Bible | null) => void
  saving: boolean
  labels?: BibleLabels
}) {
  const { t } = useTranslation()
  const [editing, setEditing] = useState(false)
  if (!bible && !editing) {
    return (
      <div className="flex flex-col items-start gap-3">
        <p className="text-muted-foreground">{t("guide.bible.empty")}</p>
        <Button size="sm" variant="outline" onClick={() => setEditing(true)}>
          {t("coloring.bible.fillManually")}
        </Button>
      </div>
    )
  }
  return (
    <BibleForm
      key={JSON.stringify(bible ?? {})}
      bible={bible ?? {}}
      onSave={onSave}
      saving={saving}
      labels={labels}
      onCancel={bible ? undefined : () => setEditing(false)}
    />
  )
}

export function BibleForm({
  bible,
  onSave,
  saving,
  labels = {},
  onCancel,
}: {
  bible: Bible
  onSave: (bible: Bible | null) => void
  saving: boolean
  labels?: BibleLabels
  onCancel?: () => void
}) {
  const { t } = useTranslation()
  const [logline, setLogline] = useState(bible.logline ?? "")
  const [summary, setSummary] = useState(bible.summary ?? "")
  const [tone, setTone] = useState(bible.tone ?? "")
  const [moral, setMoral] = useState(bible.moral ?? "")
  const [rules, setRules] = useState<string[]>(bible.world_rules ?? [])
  const [beats, setBeats] = useState<BibleBeat[]>(bible.beats ?? [])
  const locked = Boolean(bible.locked)
  const showMoral = labels.showMoral ?? true

  const draft: Bible = {
    ...bible,
    logline: logline.trim(),
    summary: summary.trim(),
    tone: tone.trim(),
    moral: moral.trim(),
    world_rules: rules.map((r) => r.trim()).filter(Boolean),
    beats: beats.filter((b) => b.label.trim() || b.summary.trim()),
  }
  const save = (extra: Partial<Bible> = {}) => onSave({ ...draft, ...extra })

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
        {locked && (
          <div className="flex flex-wrap items-center gap-2">
            <Badge>{t("coloring.bible.locked")}</Badge>
          </div>
        )}
        <Field>
          <FieldLabel htmlFor="bible-logline">
            {labels.logline ?? t("coloring.bible.fields.logline")}
          </FieldLabel>
          <FieldDescription>
            {labels.loglineHint ?? t("coloring.bible.fields.loglineHint")}
          </FieldDescription>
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
          {showMoral && (
            <Field>
              <FieldLabel htmlFor="bible-moral">{t("coloring.bible.moral")}</FieldLabel>
              <Input id="bible-moral" value={moral} onChange={(e) => setMoral(e.target.value)} />
            </Field>
          )}
        </div>
      </FieldGroup>

      <fieldset className="flex flex-col gap-3">
        <legend className="mb-2 font-semibold text-xs uppercase tracking-widest">
          {labels.rules ?? t("coloring.bible.world")}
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
          {labels.beats ?? t("coloring.bible.beats")}
        </legend>
        {beats.map((b, i) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: rows have no identity of their own
          <div key={i} className="grid gap-3 border p-3 sm:grid-cols-[minmax(0,1fr)_8rem]">
            <Field>
              <FieldLabel htmlFor={`bible-b-label-${i}`}>
                {labels.beatLabel ?? t("coloring.bible.fields.beatLabel")}
              </FieldLabel>
              <Input
                id={`bible-b-label-${i}`}
                value={b.label}
                onChange={(e) => setBeats(setAt(beats, i, { ...b, label: e.target.value }))}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor={`bible-b-pages-${i}`}>
                {labels.beatPages ?? t("coloring.bible.fields.beatPages")}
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
          {labels.addBeat ?? t("coloring.bible.addBeat")}
        </Button>
      </fieldset>

      <div className="flex flex-wrap gap-2 border-t pt-4">
        <Button type="submit" size="sm" disabled={saving}>
          {saving ? t("common.saving") : t("common.save")}
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={saving}
          onClick={() => save({ locked: !locked })}
        >
          {locked ? t("coloring.bible.unlock") : t("coloring.bible.saveAndLock")}
        </Button>
        {onCancel ? (
          <Button type="button" size="sm" variant="ghost" onClick={onCancel}>
            {t("common.cancel")}
          </Button>
        ) : (
          <Button type="button" size="sm" variant="ghost" onClick={() => onSave(null)}>
            {t("coloring.bible.clear")}
          </Button>
        )}
      </div>
      <p className="text-muted-foreground text-xs">{t("coloring.bible.lockHint")}</p>
    </form>
  )
}
