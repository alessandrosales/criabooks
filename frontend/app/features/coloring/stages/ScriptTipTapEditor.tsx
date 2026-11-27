import {
  Add01Icon,
  Heading02Icon,
  LeftToRightListBulletIcon,
  QuoteDownIcon,
  RedoIcon,
  TextBoldIcon,
  TextItalicIcon,
  UndoIcon,
} from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import Placeholder from "@tiptap/extension-placeholder"
import { EditorContent, useEditor } from "@tiptap/react"
import StarterKit from "@tiptap/starter-kit"
import { useEffect, useMemo, useRef, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Card, CardContent, CardFooter, CardHeader } from "~/components/ui/card"
import type { ColoringBook, ColoringCharacter, ColoringPage } from "~/lib/api/types"
import { useSaveOutline } from "../queries"

export type ParsedScriptPage = {
  title: string
  prompt: string
  caption_text: string
  character_ids?: string[]
}

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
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
  const lastSyncedRef = useRef(initialHtml)
  const [html, setHtml] = useState(initialHtml)
  const [dirty, setDirty] = useState(false)

  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: { levels: [2, 3] },
      }),
      Placeholder.configure({
        placeholder: t("coloring.outline.editorPlaceholder"),
      }),
    ],
    content: initialHtml,
    immediatelyRender: false,
    editorProps: {
      attributes: {
        class:
          "tiptap-script min-h-[360px] px-5 py-4 text-sm leading-relaxed text-ink focus:outline-none",
      },
    },
    onUpdate: ({ editor: ed }) => {
      const next = ed.getHTML()
      setHtml(next)
      setDirty(next !== lastSyncedRef.current)
    },
  })

  // Sync external updates (e.g. when AI finishes generating the script) into TipTap.
  useEffect(() => {
    if (!editor || initialHtml === lastSyncedRef.current) return
    lastSyncedRef.current = initialHtml
    editor.commands.setContent(initialHtml, { emitUpdate: false })
    setHtml(initialHtml)
    setDirty(false)
  }, [editor, initialHtml])

  const parsedPages = useMemo(() => htmlToPages(html, book.characters), [html, book.characters])

  const insertNewPage = () => {
    if (!editor) return
    const nextIndex = parsedPages.length + 1
    editor
      .chain()
      .focus()
      .insertContent([
        {
          type: "heading",
          attrs: { level: 2 },
          content: [{ type: "text", text: `Página ${nextIndex} — ` }],
        },
        { type: "paragraph" },
      ])
      .run()
  }

  const handleSave = () => {
    if (parsedPages.length === 0) {
      toast.error(t("coloring.outline.editorEmptyError"))
      return
    }
    saveOutline.mutate(parsedPages, {
      onSuccess: () => {
        lastSyncedRef.current = html
        setDirty(false)
        toast.success(t("coloring.outline.saved", { count: parsedPages.length }))
      },
    })
  }

  return (
    <Card className="overflow-hidden">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 border-b bg-surface/60 py-3">
        <div className="flex flex-wrap items-center gap-1">
          <Button
            type="button"
            size="xs"
            variant="outline"
            onClick={insertNewPage}
            disabled={!editor}
            className="gap-1.5"
          >
            <HugeiconsIcon icon={Add01Icon} size={13} strokeWidth={2.2} aria-hidden />
            {t("coloring.outline.insertPage")}
          </Button>
          <span aria-hidden className="mx-1 h-4 w-px bg-border" />
          <Button
            type="button"
            size="xs"
            variant={editor?.isActive("heading", { level: 2 }) ? "secondary" : "ghost"}
            onClick={() => editor?.chain().focus().toggleHeading({ level: 2 }).run()}
            disabled={!editor}
            title={t("coloring.outline.toolbar.heading")}
          >
            <HugeiconsIcon icon={Heading02Icon} size={14} strokeWidth={2} aria-hidden />
          </Button>
          <Button
            type="button"
            size="xs"
            variant={editor?.isActive("blockquote") ? "secondary" : "ghost"}
            onClick={() => editor?.chain().focus().toggleBlockquote().run()}
            disabled={!editor}
            title={t("coloring.outline.toolbar.caption")}
            className="gap-1"
          >
            <HugeiconsIcon icon={QuoteDownIcon} size={14} strokeWidth={2} aria-hidden />
            <span className="hidden sm:inline">{t("coloring.outline.toolbar.caption")}</span>
          </Button>
          <Button
            type="button"
            size="xs"
            variant={editor?.isActive("bold") ? "secondary" : "ghost"}
            onClick={() => editor?.chain().focus().toggleBold().run()}
            disabled={!editor}
            title={t("coloring.outline.toolbar.bold")}
          >
            <HugeiconsIcon icon={TextBoldIcon} size={14} strokeWidth={2} aria-hidden />
          </Button>
          <Button
            type="button"
            size="xs"
            variant={editor?.isActive("italic") ? "secondary" : "ghost"}
            onClick={() => editor?.chain().focus().toggleItalic().run()}
            disabled={!editor}
            title={t("coloring.outline.toolbar.italic")}
          >
            <HugeiconsIcon icon={TextItalicIcon} size={14} strokeWidth={2} aria-hidden />
          </Button>
          <Button
            type="button"
            size="xs"
            variant={editor?.isActive("bulletList") ? "secondary" : "ghost"}
            onClick={() => editor?.chain().focus().toggleBulletList().run()}
            disabled={!editor}
            title={t("coloring.outline.toolbar.list")}
          >
            <HugeiconsIcon icon={LeftToRightListBulletIcon} size={14} strokeWidth={2} aria-hidden />
          </Button>
          <span aria-hidden className="mx-1 h-4 w-px bg-border" />
          <Button
            type="button"
            size="xs"
            variant="ghost"
            onClick={() => editor?.chain().focus().undo().run()}
            disabled={!editor?.can().undo()}
            title={t("coloring.outline.toolbar.undo")}
          >
            <HugeiconsIcon icon={UndoIcon} size={14} strokeWidth={2} aria-hidden />
          </Button>
          <Button
            type="button"
            size="xs"
            variant="ghost"
            onClick={() => editor?.chain().focus().redo().run()}
            disabled={!editor?.can().redo()}
            title={t("coloring.outline.toolbar.redo")}
          >
            <HugeiconsIcon icon={RedoIcon} size={14} strokeWidth={2} aria-hidden />
          </Button>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="outline" className="tabular">
            {t("common.pages", { count: parsedPages.length })}
          </Badge>
          <Button
            type="button"
            size="xs"
            variant="default"
            disabled={!dirty || saveOutline.isPending || parsedPages.length === 0}
            onClick={handleSave}
          >
            {saveOutline.isPending ? t("common.saving") : t("coloring.outline.saveScript")}
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        <EditorContent editor={editor} />
      </CardContent>

      <CardFooter className="border-t bg-surface/40 py-2.5 text-xs text-muted-foreground">
        {t("coloring.outline.editorGuide")}
      </CardFooter>
    </Card>
  )
}
