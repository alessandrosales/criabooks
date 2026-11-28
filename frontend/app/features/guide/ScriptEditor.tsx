import {
  Add01Icon,
  FileEditIcon,
  GridViewIcon,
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

export type OutlineViewMode = "editor" | "cards"

export function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
}

/** Pill switcher shared by every format's outline stage: TipTap editor vs. structured cards. */
export function OutlineModeToggle({
  mode,
  onChange,
}: {
  mode: OutlineViewMode
  onChange: (mode: OutlineViewMode) => void
}) {
  const { t } = useTranslation()
  return (
    <div className="inline-flex items-center gap-1 rounded-full border bg-surface p-1">
      <Button
        type="button"
        size="xs"
        variant={mode === "editor" ? "default" : "ghost"}
        onClick={() => onChange("editor")}
        className="gap-1.5 rounded-full"
      >
        <HugeiconsIcon icon={FileEditIcon} size={13} strokeWidth={2} aria-hidden />
        {t("coloring.outline.modeEditor")}
      </Button>
      <Button
        type="button"
        size="xs"
        variant={mode === "cards" ? "default" : "ghost"}
        onClick={() => onChange("cards")}
        className="gap-1.5 rounded-full"
      >
        <HugeiconsIcon icon={GridViewIcon} size={13} strokeWidth={2} aria-hidden />
        {t("coloring.outline.modeCards")}
      </Button>
    </div>
  )
}

/**
 * Editorial TipTap script editor shared across all publication formats (coloring, comics,
 * prose, and puzzles). Each H2 heading starts a page/chapter.
 */
export function RichScriptEditor({
  initialHtml,
  countItems,
  countLabel,
  saving,
  onSave,
  placeholder,
  guideText,
  insertLabel,
  insertHeadingPrefix = "Página",
  quoteLabel,
}: {
  initialHtml: string
  countItems: (html: string) => number
  countLabel: (count: number) => string
  saving: boolean
  onSave: (html: string) => Promise<void> | void
  placeholder?: string
  guideText?: string
  insertLabel?: string
  insertHeadingPrefix?: string
  quoteLabel?: string
}) {
  const { t } = useTranslation()
  const lastSyncedRef = useRef(initialHtml)
  const [html, setHtml] = useState(initialHtml)
  const [dirty, setDirty] = useState(false)

  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: { levels: [2, 3] },
      }),
      Placeholder.configure({
        placeholder: placeholder ?? t("coloring.outline.editorPlaceholder"),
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

  const count = useMemo(() => countItems(html), [countItems, html])

  const insertNewItem = () => {
    if (!editor) return
    const nextIndex = count + 1
    editor
      .chain()
      .focus()
      .insertContent([
        {
          type: "heading",
          attrs: { level: 2 },
          content: [{ type: "text", text: `${insertHeadingPrefix} ${nextIndex} — ` }],
        },
        { type: "paragraph" },
      ])
      .run()
  }

  const handleSave = async () => {
    if (count === 0) {
      toast.error(t("coloring.outline.editorEmptyError"))
      return
    }
    try {
      await onSave(html)
      lastSyncedRef.current = html
      setDirty(false)
    } catch {
      // Mutation's onError already displays the error toast.
    }
  }

  return (
    <Card className="overflow-hidden">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 border-b bg-surface/60 py-3">
        <div className="flex flex-wrap items-center gap-1">
          <Button
            type="button"
            size="xs"
            variant="outline"
            onClick={insertNewItem}
            disabled={!editor}
            className="gap-1.5"
          >
            <HugeiconsIcon icon={Add01Icon} size={13} strokeWidth={2.2} aria-hidden />
            {insertLabel ?? t("coloring.outline.insertPage")}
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
            title={quoteLabel ?? t("coloring.outline.toolbar.caption")}
            className="gap-1"
          >
            <HugeiconsIcon icon={QuoteDownIcon} size={14} strokeWidth={2} aria-hidden />
            <span className="hidden sm:inline">
              {quoteLabel ?? t("coloring.outline.toolbar.caption")}
            </span>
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
            {countLabel(count)}
          </Badge>
          <Button
            type="button"
            size="xs"
            variant="default"
            disabled={!dirty || saving || count === 0}
            onClick={() => void handleSave()}
          >
            {saving ? t("common.saving") : t("coloring.outline.saveScript")}
          </Button>
        </div>
      </CardHeader>

      <CardContent className="p-0">
        <EditorContent editor={editor} />
      </CardContent>

      <CardFooter className="border-t bg-surface/40 py-2.5 text-muted-foreground text-xs">
        {guideText ?? t("coloring.outline.editorGuide")}
      </CardFooter>
    </Card>
  )
}
