import { useEffect, useState } from "react"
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
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Textarea } from "~/components/ui/textarea"
import type { ColoringBook } from "~/lib/api/types"
import { JobButton, RevisionImage, StatusBadge } from "../components"
import { useSetCover } from "../queries"

export function CoverStage({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const save = useSetCover(book.id)
  const [title, setTitle] = useState(book.cover.title)
  const [prompt, setPrompt] = useState(book.cover.prompt)
  useEffect(() => {
    setTitle(book.cover.title)
    setPrompt(book.cover.prompt)
  }, [book.cover.title, book.cover.prompt])
  const dirty = title !== book.cover.title || prompt !== book.cover.prompt
  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,28rem)]">
      <Card id="cover-form" className="scroll-mt-24">
        <CardHeader>
          <CardTitle>{t("coloring.cover.title")}</CardTitle>
          <CardDescription>{t("coloring.cover.hint")}</CardDescription>
          <CardAction>
            <StatusBadge status={book.cover.status} />
          </CardAction>
        </CardHeader>
        <CardContent>
          <FieldGroup>
            <Field>
              <FieldLabel htmlFor="cover-title">{t("coloring.cover.bookTitle")}</FieldLabel>
              <Input
                id="cover-title"
                value={title}
                placeholder={book.title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </Field>
            <Field>
              <FieldLabel htmlFor="cover-prompt">{t("coloring.cover.direction")}</FieldLabel>
              <Textarea
                id="cover-prompt"
                value={prompt}
                rows={6}
                onChange={(e) => setPrompt(e.target.value)}
              />
              <FieldDescription>{t("coloring.cover.directionHint")}</FieldDescription>
            </Field>
            {book.cover.error && <p className="text-destructive text-sm">{book.cover.error}</p>}
            <div className="flex flex-wrap gap-2">
              <Button
                disabled={!dirty || save.isPending}
                onClick={() => save.mutate({ title, prompt })}
              >
                {t("common.save")}
              </Button>
              <JobButton
                publicationId={book.id}
                job="cover"
                variant="default"
                size="default"
                disabled={dirty}
              >
                {book.cover.revision_id
                  ? t("coloring.cover.regenerate")
                  : t("coloring.cover.generate")}
              </JobButton>
              <JobButton
                publicationId={book.id}
                job="finishing"
                size="default"
                disabled={book.pages.length === 0}
              >
                {t("coloring.cover.finishing")}
              </JobButton>
            </div>
            {dirty && (
              <p className="text-muted-foreground text-xs">{t("coloring.cover.saveFirst")}</p>
            )}
          </FieldGroup>
        </CardContent>
      </Card>
      <RevisionImage
        revisionId={book.cover.revision_id}
        alt={t("coloring.cover.title")}
        className="aspect-[17/22] w-full border"
        fallback={t("coloring.cover.empty")}
      />
    </div>
  )
}
