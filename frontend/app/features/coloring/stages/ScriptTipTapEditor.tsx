import { useCallback, useMemo } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { escapeHtml, RichScriptEditor } from "~/features/guide/ScriptEditor"
import type { ColoringBook, ColoringCharacter, ColoringPage } from "~/lib/api/types"
import { useSaveOutline } from "../queries"

export type ParsedScriptPage = {
  title: string
  prompt: string
  caption_text: string
  character_ids?: string[]
}

/** Serializes the book's structured pages into an editorial TipTap HTML document. */
export function pagesToHtml(pages: ColoringPage[]): string {
  if (pages.length === 0) return ""
  return pages
    .map((page) => {
      const heading = escapeHtml(page.title.trim() || `Página ${page.index}`)
      const parts = [`<h2>${heading}</h2>`]
      const sceneLines = page.prompt
        .split(/\n+/)
        .map((line) => line.trim())
        .filter(Boolean)
      for (const line of sceneLines) {
        parts.push(`<p>${escapeHtml(line)}</p>`)
      }
      if (page.caption_text.trim()) {
        parts.push(`<blockquote><p>${escapeHtml(page.caption_text.trim())}</p></blockquote>`)
      }
      return parts.join("")
    })
    .join("")
}

function detectCharacters(text: string, characters: ColoringCharacter[]): string[] | undefined {
  if (characters.length === 0) return undefined
  const lower = text.toLowerCase()
  const matched = characters
    .filter((c) => c.name.trim().length > 0 && lower.includes(c.name.trim().toLowerCase()))
    .map((c) => c.id)
  return matched.length > 0 ? matched : undefined
}

/**
 * Parses a TipTap HTML document into structured pages:
 * - Each heading (`h1`/`h2`/`h3`) starts a new page (using its text as `title`).
 * - Paragraphs and list items under a heading become the scene `prompt`.
 * - Blockquotes under a heading become `caption_text`.
 * - If the author writes plain paragraphs without headings, each paragraph becomes a page.
 */
export function htmlToPages(html: string, characters: ColoringCharacter[]): ParsedScriptPage[] {
  if (typeof DOMParser === "undefined") return []
  const doc = new DOMParser().parseFromString(html, "text/html")
  const nodes = Array.from(doc.body.children)
  const hasHeadings = nodes.some((el) => /^H[1-3]$/.test(el.tagName))

  if (!hasHeadings) {
    const pages: ParsedScriptPage[] = []
    for (const el of nodes) {
      const text = (el.textContent ?? "").trim()
      if (!text) continue
      pages.push({
        title: `Página ${pages.length + 1}`,
        prompt: text,
        caption_text: "",
        character_ids: detectCharacters(text, characters),
      })
    }
    return pages
  }

  const pages: ParsedScriptPage[] = []
  let current: { title: string; prompts: string[]; captions: string[] } | null = null

  const flush = () => {
    if (!current) return
    const prompt = current.prompts.join("\n").trim()
    const caption = current.captions.join(" ").trim()
    if (!current.title && !prompt && !caption) return
    const combined = `${current.title} ${prompt} ${caption}`
    pages.push({
      title: current.title || `Página ${pages.length + 1}`,
      prompt,
      caption_text: caption,
      character_ids: detectCharacters(combined, characters),
    })
  }

  for (const el of nodes) {
    const text = (el.textContent ?? "").trim()
    if (/^H[1-3]$/.test(el.tagName)) {
      flush()
      current = { title: text, prompts: [], captions: [] }
      continue
    }
    if (!text) continue
    if (!current) {
      current = { title: `Página ${pages.length + 1}`, prompts: [], captions: [] }
    }
    if (el.tagName === "BLOCKQUOTE") {
      current.captions.push(text)
    } else if (el.tagName === "UL" || el.tagName === "OL") {
      const items = Array.from(el.querySelectorAll("li"))
        .map((li) => (li.textContent ?? "").trim())
        .filter(Boolean)
      if (items.length > 0) current.prompts.push(items.join("; "))
    } else {
      current.prompts.push(text)
    }
  }
  flush()
  return pages
}

export function ScriptTipTapEditor({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const saveOutline = useSaveOutline(book.id)
  const initialHtml = useMemo(() => pagesToHtml(book.pages), [book.pages])
  const countItems = useCallback(
    (html: string) => htmlToPages(html, book.characters).length,
    [book.characters],
  )

  return (
    <RichScriptEditor
      initialHtml={initialHtml}
      countItems={countItems}
      countLabel={(count) => t("common.pages", { count })}
      saving={saveOutline.isPending}
      onSave={async (html) => {
        const parsed = htmlToPages(html, book.characters)
        await saveOutline.mutateAsync(parsed)
        toast.success(t("coloring.outline.saved", { count: parsed.length }))
      }}
    />
  )
}
