import { FileEditIcon, GridViewIcon, SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useState } from "react"
import { useTranslation } from "react-i18next"

import { Button } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { Checkbox } from "~/components/ui/checkbox"
import { Field, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Textarea } from "~/components/ui/textarea"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { ColoringBook, ColoringPage } from "~/lib/api/types"
import { JobButton, StatusBadge } from "../components"
import { useAddPage, useDeletePage, usePatchPage } from "../queries"
import { ScriptTipTapEditor } from "./ScriptTipTapEditor"

export function OutlineStage({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const add = useAddPage(book.id)
  const [mode, setMode] = useState<"editor" | "cards">("editor")
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex items-center gap-1 rounded-full border bg-surface p-1">
          <Button
            type="button"
            size="xs"
            variant={mode === "editor" ? "default" : "ghost"}
            onClick={() => setMode("editor")}
            className="gap-1.5 rounded-full"
          >
            <HugeiconsIcon icon={FileEditIcon} size={13} strokeWidth={2} aria-hidden />
            {t("coloring.outline.modeEditor")}
          </Button>
          <Button
            type="button"
            size="xs"
            variant={mode === "cards" ? "default" : "ghost"}
            onClick={() => setMode("cards")}
            className="gap-1.5 rounded-full"
          >
            <HugeiconsIcon icon={GridViewIcon} size={13} strokeWidth={2} aria-hidden />
            {t("coloring.outline.modeCards")}
          </Button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <JobButton
            publicationId={book.id}
            job="blueprint"
            variant="outline"
            disabled={!book.briefing_ready}
          >
            <HugeiconsIcon icon={SparklesIcon} size={14} strokeWidth={2} aria-hidden />
            {book.pages.length > 0
              ? t("coloring.outline.rewriteAi")
              : t("coloring.outline.writeAi")}
          </JobButton>
          {mode === "cards" && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => add.mutate({})}
              disabled={add.isPending}
            >
              {t("coloring.outline.addPage")}
            </Button>
          )}
        </div>
      </div>

      {!book.briefing_ready && (
        <p className="text-muted-foreground text-sm">{t("coloring.outline.needBriefing")}</p>
      )}

      <InlineJobStatus publicationId={book.id} types={["coloring.blueprint"]} />

      {mode === "editor" ? (
        <ScriptTipTapEditor book={book} />
      ) : (
        <ol id="script" className="grid scroll-mt-24 gap-4 xl:grid-cols-2">
          {book.pages.map((page) => (
            <li key={page.id}>
              <PageEditor book={book} page={page} />
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

function PageEditor({ book, page }: { book: ColoringBook; page: ColoringPage }) {
  const { t } = useTranslation()
  const patch = usePatchPage(book.id)
  const remove = useDeletePage(book.id)
  const [title, setTitle] = useState(page.title)
  const [prompt, setPrompt] = useState(page.prompt)
  const [caption, setCaption] = useState(page.caption_text)
  const dirty = title !== page.title || prompt !== page.prompt || caption !== page.caption_text
  const toggleCharacter = (id: string, on: boolean) => {
    const next = on ? [...page.character_ids, id] : page.character_ids.filter((c) => c !== id)
    patch.mutate({ pageId: page.id, character_ids: next })
  }
  return (
    <Card size="sm" className="h-full">
      <CardHeader>
        <CardTitle>{t("coloring.outline.page", { index: page.index })}</CardTitle>
        {page.beat && <CardDescription>{page.beat}</CardDescription>}
        <CardAction>
          <StatusBadge status={page.status} />
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <Field>
          <FieldLabel htmlFor={`t-${page.id}`}>{t("coloring.outline.pageTitle")}</FieldLabel>
          <Input id={`t-${page.id}`} value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <Field>
          <FieldLabel htmlFor={`p-${page.id}`}>{t("coloring.outline.scene")}</FieldLabel>
          <Textarea
            id={`p-${page.id}`}
            value={prompt}
            rows={4}
            onChange={(e) => setPrompt(e.target.value)}
          />
        </Field>
        <Field>
          <FieldLabel htmlFor={`c-${page.id}`}>{t("coloring.outline.caption")}</FieldLabel>
          <Input id={`c-${page.id}`} value={caption} onChange={(e) => setCaption(e.target.value)} />
        </Field>
        {book.characters.length > 0 && (
          <fieldset className="flex flex-wrap gap-4 text-sm">
            <legend className="mb-2 font-semibold text-xs uppercase tracking-widest">
              {t("coloring.outline.cast")}
            </legend>
            {book.characters.map((c) => (
              <Field key={c.id} orientation="horizontal" className="w-auto">
                <Checkbox
                  id={`cast-${page.id}-${c.id}`}
                  checked={page.character_ids.includes(c.id)}
                  onCheckedChange={(on) => toggleCharacter(c.id, Boolean(on))}
                />
                <FieldLabel htmlFor={`cast-${page.id}-${c.id}`}>{c.name}</FieldLabel>
              </Field>
            ))}
          </fieldset>
        )}
        <div className="flex gap-2">
          <Button
            size="xs"
            disabled={!dirty || patch.isPending}
            onClick={() => patch.mutate({ pageId: page.id, title, prompt, caption_text: caption })}
          >
            {t("common.save")}
          </Button>
          <Button size="xs" variant="ghost" onClick={() => remove.mutate(page.id)}>
            {t("common.delete")}
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
