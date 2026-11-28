import { describe, expect, it } from "vitest"

import {
  initialValues,
  issuesByField,
  type JsonSchema,
  parseSchema,
  toPayload,
} from "./json-schema"

// Shape produced by Pydantic for WordSearchBriefing + WordSearchSettings.
const schema: JsonSchema = {
  type: "object",
  required: ["themes"],
  $defs: { Difficulty: { enum: ["easy", "medium", "hard"], type: "string", title: "Difficulty" } },
  properties: {
    themes: { type: "array", items: { type: "string" }, minItems: 1, title: "Temas" },
    audience: { type: "string", default: "adultos", title: "Público" },
    notes: { type: "string", title: "Notas", "x-ui-widget": "textarea" },
    puzzle_count: { type: "integer", default: 50, minimum: 1, maximum: 500, title: "Quantidade" },
    difficulty: {
      $ref: "#/$defs/Difficulty",
      default: "medium",
      title: "Dificuldade",
      "x-enum-labels": { easy: "Fácil", medium: "Médio", hard: "Difícil" },
    },
    strip_accents: { type: "boolean", default: true, title: "Remover acentos" },
    seed: { anyOf: [{ type: "integer" }, { type: "null" }], default: null, title: "Seed" },
    hidden_field: { type: "string", default: "kids", title: "Categoria", "x-ui-hidden": true },
    nested: { type: "object", title: "Não suportado" },
  },
}

describe("parseSchema", () => {
  const fields = parseSchema(schema)
  const byName = Object.fromEntries(fields.map((f) => [f.name, f]))

  it("maps every supported field kind", () => {
    expect(fields.map((f) => [f.name, f.kind])).toEqual([
      ["themes", "list"],
      ["audience", "text"],
      ["notes", "textarea"],
      ["puzzle_count", "integer"],
      ["difficulty", "enum"],
      ["strip_accents", "boolean"],
      ["seed", "integer"],
    ])
  })

  it("resolves $ref enums with pt-BR labels", () => {
    expect(byName.difficulty.options).toEqual([
      { value: "easy", label: "Fácil" },
      { value: "medium", label: "Médio" },
      { value: "hard", label: "Difícil" },
    ])
  })

  it("detects nullable and required fields and bounds", () => {
    expect(byName.seed.nullable).toBe(true)
    expect(byName.themes.required).toBe(true)
    expect(byName.audience.required).toBe(false)
    expect([byName.puzzle_count.min, byName.puzzle_count.max]).toEqual([1, 500])
  })
})

describe("values", () => {
  const fields = parseSchema(schema)

  it("starts from defaults, or from saved data", () => {
    expect(initialValues(fields)).toMatchObject({
      themes: "",
      audience: "adultos",
      puzzle_count: "50",
      difficulty: "medium",
      strip_accents: true,
      seed: "",
    })
    expect(initialValues(fields, { themes: ["a", "b"], seed: 7 })).toMatchObject({
      themes: "a\nb",
      seed: "7",
    })
  })

  it("builds the request body", () => {
    const values = {
      ...initialValues(fields),
      themes: " frutas \n\n profissões ",
      puzzle_count: "12",
      notes: "  ",
    }
    expect(toPayload(fields, values)).toEqual({
      themes: ["frutas", "profissões"],
      audience: "adultos",
      puzzle_count: 12,
      difficulty: "medium",
      strip_accents: true,
      seed: null,
    })
  })

  it("passes unparseable numbers through for the server to reject", () => {
    const values = { ...initialValues(fields), puzzle_count: "doze" }
    expect(toPayload(fields, values).puzzle_count).toBe("doze")
  })
})

describe("issuesByField", () => {
  it("keeps the first message per field and collects the rest", () => {
    const result = issuesByField([
      { code: "too_short", message: "vazio", path: ["themes"] },
      { code: "x", message: "segundo", path: ["themes", 0] },
      { code: "rule", message: "geral", path: [] },
    ])
    expect(result).toEqual({ fields: { themes: "vazio" }, general: ["geral"] })
  })
})
