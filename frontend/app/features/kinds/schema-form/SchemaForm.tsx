import { type FormEvent, useEffect, useMemo, useState } from "react"
import { useTranslation } from "react-i18next"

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

type Props = {
  schema: JsonSchema
  value: Record<string, unknown> | null | undefined
  onSubmit: (payload: Record<string, unknown>) => Promise<unknown>
  submitLabel?: string
  idPrefix: string
}

/** Generic form for any Kind's JSON Schema (ADR-0013). Validation errors come from the API. */
export function SchemaForm({ schema, value, onSubmit, submitLabel, idPrefix }: Props) {
  const { t } = useTranslation()
  const fields = useMemo(() => parseSchema(schema), [schema])
  const [values, setValues] = useState<FormValues>(() => initialValues(fields, value))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [general, setGeneral] = useState<string[]>([])
  const [pending, setPending] = useState(false)

  useEffect(() => {
    setValues(initialValues(fields, value))
  }, [fields, value])

  if (fields.length === 0) {
    return <p className="text-muted-foreground text-sm">{t("briefing.unsupported")}</p>
  }

  const set = (name: string, next: string | boolean) => {
    setValues((current) => ({ ...current, [name]: next }))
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

  return (
    <form onSubmit={submit} noValidate>
      <FieldGroup>
        <div className="grid gap-x-8 gap-y-6 lg:grid-cols-2">
          {fields.map((field) => (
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
                error={errors[field.name]}
                onChange={(next) => set(field.name, next)}
              />
            </div>
          ))}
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
  error?: string
  onChange: (value: string | boolean) => void
}

function SchemaField({ id, field, value, error, onChange }: FieldProps) {
  const { t } = useTranslation()
  const invalid = Boolean(error)
  const hint =
    field.kind === "list"
      ? (field.description ?? t("form.listHint"))
      : field.nullable
        ? [field.description, t("form.nullableHint")].filter(Boolean).join(" ")
        : field.description
  const text = typeof value === "string" ? value : ""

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
      <FieldLabel htmlFor={id}>
        {field.label}
        {field.required && <span className="sr-only"> ({t("form.required")})</span>}
      </FieldLabel>
      {field.kind === "enum" ? (
        <Select
          value={text}
          items={field.options}
          onValueChange={(next) => onChange(String(next ?? ""))}
        >
          <SelectTrigger id={id} aria-invalid={invalid} className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {field.options?.map((option) => (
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
