/**
 * Turns the JSON Schema a Kind exposes (Pydantic `model_json_schema()`) into form fields.
 * Pure functions only, so the form logic is unit-tested without rendering (ADR-0013).
 */

export type JsonSchema = {
  type?: string
  title?: string
  description?: string
  default?: unknown
  enum?: unknown[]
  minimum?: number
  maximum?: number
  minLength?: number
  maxLength?: number
  minItems?: number
  items?: JsonSchema
  anyOf?: JsonSchema[]
  $ref?: string
  properties?: Record<string, JsonSchema>
  required?: string[]
  $defs?: Record<string, JsonSchema>
  "x-ui-widget"?: string
  "x-ui-hidden"?: boolean
  "x-enum-labels"?: Record<string, string>
  "x-depends-on"?: string
  "x-options-by"?: Record<string, { value: string; label: string }[]>
  /** Text the AI can write (book texts in the settings). */
  "x-ui-suggest"?: boolean
}

export type FieldKind = "text" | "textarea" | "integer" | "number" | "boolean" | "enum" | "list"

export type FieldSpec = {
  name: string
  kind: FieldKind
  label: string
  description?: string
  required: boolean
  nullable: boolean
  defaultValue: unknown
  min?: number
  max?: number
  options?: { value: string; label: string }[]
  dependsOn?: string
  optionsBy?: Record<string, { value: string; label: string }[]>
  suggest?: boolean
}

/** Raw editor state: numbers and lists are kept as text until submit. */
export type FormValues = Record<string, string | boolean>

export type Issue = { code: string; message: string; path: (string | number)[] }

function resolveRef(schema: JsonSchema, root: JsonSchema): JsonSchema {
  if (!schema.$ref) return schema
  const name = schema.$ref.split("/").pop() ?? ""
  return { ...(root.$defs?.[name] ?? {}), ...withoutRef(schema) }
}

function withoutRef(schema: JsonSchema): JsonSchema {
  const { $ref: _ignored, ...rest } = schema
  return rest
}

function unwrapNullable(schema: JsonSchema): { schema: JsonSchema; nullable: boolean } {
  const variants = schema.anyOf
  if (!variants) return { schema, nullable: false }
  const nonNull = variants.filter((v) => v.type !== "null")
  if (nonNull.length !== 1) return { schema, nullable: false }
  return { schema: { ...withoutAnyOf(schema), ...nonNull[0] }, nullable: true }
}

function withoutAnyOf(schema: JsonSchema): JsonSchema {
  const { anyOf: _ignored, ...rest } = schema
  return rest
}

function kindOf(schema: JsonSchema): FieldKind | null {
  if (schema.enum) return "enum"
  switch (schema.type) {
    case "string":
      return schema["x-ui-widget"] === "textarea" ? "textarea" : "text"
    case "integer":
      return "integer"
    case "number":
      return "number"
    case "boolean":
      return "boolean"
    case "array":
      return schema.items?.type === "string" ? "list" : null
    default:
      return null
  }
}

export function parseSchema(root: JsonSchema): FieldSpec[] {
  const required = new Set(root.required ?? [])
  const fields: FieldSpec[] = []
  for (const [name, raw] of Object.entries(root.properties ?? {})) {
    const { schema: unwrapped, nullable } = unwrapNullable(raw)
    const schema = resolveRef(unwrapped, root)
    if (raw["x-ui-hidden"] || schema["x-ui-hidden"]) continue
    const kind = kindOf(schema)
    if (!kind) continue // unsupported shapes need a Kind-specific editor
    const labels = schema["x-enum-labels"] ?? raw["x-enum-labels"] ?? {}
    const dependsOn = schema["x-depends-on"] ?? raw["x-depends-on"]
    const optionsBy = schema["x-options-by"] ?? raw["x-options-by"]
    fields.push({
      name,
      kind: optionsBy ? "enum" : kind,
      label: raw.title ?? schema.title ?? name,
      description: raw.description ?? schema.description,
      required: required.has(name),
      nullable,
      defaultValue: raw.default ?? schema.default,
      min: schema.minimum ?? schema.minItems ?? schema.minLength,
      max: schema.maximum ?? schema.maxLength,
      options: schema.enum?.map((v) => ({
        value: String(v),
        label: labels[String(v)] ?? String(v),
      })),
      dependsOn,
      optionsBy,
      suggest: Boolean(raw["x-ui-suggest"] ?? schema["x-ui-suggest"]),
    })
  }
  return fields
}

function toEditorValue(field: FieldSpec, value: unknown): string | boolean {
  if (field.kind === "boolean") return value === true
  if (value === null || value === undefined) return ""
  if (field.kind === "list") return Array.isArray(value) ? value.join("\n") : ""
  return String(value)
}

export function initialValues(
  fields: FieldSpec[],
  data?: Record<string, unknown> | null,
): FormValues {
  const values: FormValues = {}
  for (const field of fields) {
    const current = data && field.name in data ? data[field.name] : field.defaultValue
    values[field.name] = toEditorValue(field, current)
  }
  return values
}

/**
 * Editor state → request body. Empty optional inputs are omitted (the server fills
 * defaults) or sent as null when the field is nullable. Validation stays server-side.
 */
export function toPayload(fields: FieldSpec[], values: FormValues): Record<string, unknown> {
  const payload: Record<string, unknown> = {}
  for (const field of fields) {
    const raw = values[field.name]
    if (field.kind === "boolean") {
      payload[field.name] = raw === true
      continue
    }
    const text = typeof raw === "string" ? raw.trim() : ""
    if (field.kind === "list") {
      payload[field.name] = text
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean)
      continue
    }
    if (text === "") {
      if (field.nullable) payload[field.name] = null
      else if (field.required) payload[field.name] = ""
      continue
    }
    if (field.kind === "integer" || field.kind === "number") {
      const n = Number(text.replace(",", "."))
      payload[field.name] = Number.isFinite(n) ? n : text // let the server report it
      continue
    }
    payload[field.name] = text
  }
  return payload
}

/** Server issues (path[0] is the field name) → one message per field; the rest is general. */
export function issuesByField(issues: Issue[]): {
  fields: Record<string, string>
  general: string[]
} {
  const fields: Record<string, string> = {}
  const general: string[] = []
  for (const issue of issues) {
    const name = issue.path[0]
    if (typeof name === "string" && !(name in fields)) fields[name] = issue.message
    else if (typeof name !== "string") general.push(issue.message)
  }
  return { fields, general }
}
