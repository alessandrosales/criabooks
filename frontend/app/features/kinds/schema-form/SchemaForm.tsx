import { LanguageSkillIcon, Loading03Icon, SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, useEffect, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Button } from "~/components/ui/button"
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { Switch } from "~/components/ui/switch"
import { Textarea } from "~/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipTrigger } from "~/components/ui/tooltip"
import { ApiError } from "~/lib/api/client"
import {
  type FieldSpec,
  type FormValues,
  initialValues,
  issuesByField,
  type JsonSchema,
  parseSchema,
  toPayload,
} from "./json-schema"

export type SuggestResult = {
  suggestions: Record<string, unknown>
  /** Brazilian Portuguese translation of each suggestion (texts written in another language). */
  translations?: Record<string, string>
}

type Props = {
  schema: JsonSchema
  value: Record<string, unknown> | null | undefined
  onSubmit: (payload: Record<string, unknown>) => Promise<unknown>
  onSuggest?: (field: string | null, current: Record<string, unknown>) => Promise<SuggestResult>
  /** Only fields marked `x-ui-suggest` get the button (the settings form). */
  suggestMarkedOnly?: boolean
  /** When set, `x-ui-suggest` fields show a tooltip with their pt-BR translation. */
  onTranslate?: (texts: Record<string, string>) => Promise<Record<string, string>>
  submitLabel?: string
  idPrefix: string
}

const translationKey = (field: string, text: string) => `${field}\u0000${text}`

/** Generic form for any Kind's JSON Schema (ADR-0013). Validation errors come from the API. */
export function SchemaForm({
  schema,
  value,
  onSubmit,
  onSuggest,
  suggestMarkedOnly,
  onTranslate,
  submitLabel,
  idPrefix,
}: Props) {
  const { t } = useTranslation()
  const fields = useMemo(() => parseSchema(schema), [schema])
  const [values, setValues] = useState<FormValues>(() => initialValues(fields, value))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [general, setGeneral] = useState<string[]>([])
  const [pending, setPending] = useState(false)
  const [suggesting, setSuggesting] = useState<string | null>(null)
  // pt-BR translations keyed by field + exact text, so an edit asks for a fresh one.
  const [translations, setTranslations] = useState<Record<string, string>>({})
  const [translating, setTranslating] = useState<string | null>(null)

  useEffect(() => {
    setValues(initialValues(fields, value))
  }, [fields, value])

  if (fields.length === 0) {
    return <p className="text-muted-foreground text-sm">{t("briefing.unsupported")}</p>
  }

  const set = (name: string, next: string | boolean) => {
    setValues((current) => {
      const updated: FormValues = { ...current, [name]: next }
      // Reset dependent selects when their current value is no longer valid for the parent choice
      for (const f of fields) {
        if (f.dependsOn === name && f.optionsBy) {
          const allowed = f.optionsBy[String(next)] ?? f.optionsBy[""] ?? []
          const curVal = String(updated[f.name] ?? "")
          if (!allowed.some((opt) => opt.value === curVal)) {
            updated[f.name] = ""
          }
        }
      }
      return updated
    })
    setErrors(({ [name]: _cleared, ...rest }) => rest)
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setPending(true)
    setErrors({})
    setGeneral([])
    try {
      await onSubmit(toPayload(fields, values))
    } catch (error) {
      if (error instanceof ApiError && error.issues.length > 0) {
        const mapped = issuesByField(error.issues)
        setErrors(mapped.fields)
        setGeneral(mapped.general)
      } else {
        setGeneral([error instanceof Error ? error.message : t("common.error")])
      }
    } finally {
      setPending(false)
    }
  }

  const handleSuggest = async (fieldName: string | null) => {
    if (!onSuggest) return
    const key = fieldName ?? "__all__"
    setSuggesting(key)
    try {
      const { suggestions, translations: translated } = await onSuggest(
        fieldName,
        toPayload(fields, values),
      )
      if (translated) {
        setTranslations((current) => {
          const next = { ...current }
          for (const [k, v] of Object.entries(translated)) {
            const text = suggestions[k]
            if (typeof text === "string") next[translationKey(k, text)] = v
          }
          return next
        })
      }
      setValues((current) => {
        const next: FormValues = { ...current }
        for (const [k, v] of Object.entries(suggestions)) {
          if (Array.isArray(v)) {
            next[k] = v.map(String).join("\n")
          } else if (typeof v === "string") {
            next[k] = v
          }
        }
        return next
      })
      toast.success(t("form.suggested"))
    } catch (error) {
      toast.error(error instanceof Error ? error.message : t("common.error"))
    } finally {
      setSuggesting(null)
    }
  }

  const canSuggest = (field: FieldSpec) =>
    Boolean(onSuggest) &&
    (field.kind === "text" || field.kind === "textarea" || field.kind === "list") &&
    (!suggestMarkedOnly || field.suggest === true)

  const translate = async (fieldName: string, text: string) => {
    if (!onTranslate || !text.trim() || translations[translationKey(fieldName, text)]) return
    setTranslating(fieldName)
    try {
      const result = await onTranslate({ [fieldName]: text })
      const translated = result[fieldName]
      if (translated) {
        setTranslations((current) => ({
          ...current,
          [translationKey(fieldName, text)]: translated,
        }))
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : t("common.error"))
    } finally {
      setTranslating(null)
    }
  }

  return (
    <form onSubmit={submit} noValidate>
      <FieldGroup>
        {fields.some(canSuggest) && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-b pb-4">
            <p className="text-ink-soft text-xs">{t("form.suggestHint")}</p>
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={suggesting !== null}
              onClick={() => void handleSuggest(null)}
            >
              <HugeiconsIcon
                icon={suggesting === "__all__" ? Loading03Icon : SparklesIcon}
                size={15}
                strokeWidth={1.9}
                className={suggesting === "__all__" ? "animate-spin" : undefined}
                aria-hidden
              />
              {suggesting === "__all__" ? t("form.suggesting") : t("form.suggestAll")}
            </Button>
          </div>
        )}
        <div className="grid gap-x-8 gap-y-6 lg:grid-cols-2">
          {fields.map((field) => {
            const canSuggestField = canSuggest(field)
            const text = typeof values[field.name] === "string" ? String(values[field.name]) : ""
            const showTranslation = Boolean(onTranslate) && field.suggest === true
            return (
              <div
                key={field.name}
                className={
                  field.kind === "textarea" || field.kind === "list" ? "lg:col-span-2" : undefined
                }
              >
                <SchemaField
                  id={`${idPrefix}-${field.name}`}
                  field={field}
                  value={values[field.name]}
                  allValues={values}
                  error={errors[field.name]}
                  suggesting={suggesting === field.name}
                  suggestDisabled={suggesting !== null}
                  onSuggest={canSuggestField ? () => void handleSuggest(field.name) : undefined}
                  translation={
                    showTranslation
                      ? (translations[translationKey(field.name, text)] ?? null)
                      : undefined
                  }
                  translating={translating === field.name}
                  onTranslationOpen={() => void translate(field.name, text)}
                  onChange={(next) => set(field.name, next)}
                />
              </div>
            )
          })}
        </div>
        {general.length > 0 && <FieldError>{general.join(" ")}</FieldError>}
        <Button type="submit" disabled={pending} className="w-fit">
          {pending ? t("common.saving") : (submitLabel ?? t("common.save"))}
        </Button>
      </FieldGroup>
    </form>
  )
}

type FieldProps = {
  id: string
  field: FieldSpec
  value: string | boolean | undefined
  allValues: FormValues
  error?: string
  suggesting?: boolean
  suggestDisabled?: boolean
  onSuggest?: () => void
  /** pt-BR translation: undefined = no tooltip, null = not fetched yet. */
  translation?: string | null
  translating?: boolean
  onTranslationOpen?: () => void
  onChange: (value: string | boolean) => void
}

function SchemaField({
  id,
  field,
  value,
  allValues,
  error,
  suggesting,
  suggestDisabled,
  onSuggest,
  translation,
  translating,
  onTranslationOpen,
  onChange,
}: FieldProps) {
  const { t } = useTranslation()
  const invalid = Boolean(error)
  const hint =
    field.kind === "list"
      ? (field.description ?? t("form.listHint"))
      : field.nullable
        ? [field.description, t("form.nullableHint")].filter(Boolean).join(" ")
        : field.description
  const text = typeof value === "string" ? value : ""
  const resolvedOptions =
    field.dependsOn && field.optionsBy
      ? (field.optionsBy[String(allValues[field.dependsOn] ?? "")] ?? field.optionsBy[""] ?? [])
      : field.options

  if (field.kind === "boolean") {
    return (
      <Field orientation="horizontal" data-invalid={invalid}>
        <Switch id={id} checked={value === true} onCheckedChange={(checked) => onChange(checked)} />
        <FieldLabel htmlFor={id}>{field.label}</FieldLabel>
        {error && <FieldError>{error}</FieldError>}
      </Field>
    )
  }

  return (
    <Field data-invalid={invalid}>
      <div className="flex items-center justify-between gap-2">
        <FieldLabel htmlFor={id}>
          {field.label}
          {field.required && <span className="sr-only"> ({t("form.required")})</span>}
        </FieldLabel>
        <div className="flex items-center gap-1">
          {translation !== undefined && (
            <Tooltip onOpenChange={(open) => open && onTranslationOpen?.()}>
              <TooltipTrigger
                render={
                  <button
                    type="button"
                    aria-label={t("form.translation")}
                    className="grid size-6 cursor-help place-items-center text-ink-soft hover:text-deep"
                  />
                }
              >
                <HugeiconsIcon icon={LanguageSkillIcon} size={14} strokeWidth={1.9} aria-hidden />
              </TooltipTrigger>
              <TooltipContent side="top" align="end" className="max-w-sm whitespace-pre-line">
                <span>
                  <strong className="block font-medium">{t("form.translation")}</strong>
                  {!text.trim()
                    ? t("form.translationEmpty")
                    : translating && !translation
                      ? t("form.translating")
                      : (translation ?? t("form.translating"))}
                </span>
              </TooltipContent>
            </Tooltip>
          )}
          {onSuggest && (
            <Button
              type="button"
              variant="ghost"
              size="xs"
              disabled={suggestDisabled}
              onClick={onSuggest}
              className="h-6 gap-1 px-2 text-xs text-deep hover:bg-mint-soft"
            >
              <HugeiconsIcon
                icon={suggesting ? Loading03Icon : SparklesIcon}
                size={13}
                strokeWidth={1.9}
                className={suggesting ? "animate-spin" : undefined}
                aria-hidden
              />
              {suggesting ? t("form.suggesting") : t("form.suggest")}
            </Button>
          )}
        </div>
      </div>
      {field.kind === "enum" ? (
        <Select
          value={text}
          items={resolvedOptions}
          onValueChange={(next) => onChange(String(next ?? ""))}
        >
          <SelectTrigger id={id} aria-invalid={invalid} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {resolvedOptions?.map((option) => (
              <SelectItem key={option.value} value={option.value}>
                {option.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      ) : field.kind === "textarea" || field.kind === "list" ? (
        <Textarea
          id={id}
          value={text}
          aria-invalid={invalid}
          rows={field.kind === "list" ? 4 : 3}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : (
        <Input
          id={id}
          value={text}
          aria-invalid={invalid}
          inputMode={field.kind === "integer" || field.kind === "number" ? "numeric" : undefined}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
      {hint && <FieldDescription>{hint}</FieldDescription>}
      {error && <FieldError>{error}</FieldError>}
    </Field>
  )
}
