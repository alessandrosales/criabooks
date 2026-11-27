import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Textarea } from "~/components/ui/textarea"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { ColoringBook, ColoringCharacter } from "~/lib/api/types"
import { FileButton, JobButton, RevisionImage, StatusBadge } from "../components"
import {
  useAddCharacter,
  useAnchorActions,
  useDeleteCharacter,
  usePatchCharacter,
  useSetBible,
  useUploadCharacterReference,
} from "../queries"

type Bible = {
  title?: string
  logline?: string
  summary?: string
  tone?: string
  moral?: string
  world_rules?: string[]
  characters?: { name: string; role?: string; look?: string; personality?: string }[]
  beats?: { label: string; summary: string; pages?: string }[]
  locked?: boolean
}

export type GuideSection = "all" | "anchor" | "bible" | "cast"

export function IdentityStage({
  book,
  section = "all",
}: {
  book: ColoringBook
  section?: GuideSection
}) {
  if (section === "anchor") return <AnchorCard book={book} />
  if (section === "bible") return <BibleCard book={book} />
  if (section === "cast") return <CastCard book={book} />
  return (
    <div className="grid gap-6 2xl:grid-cols-2">
      <AnchorCard book={book} />
      <BibleCard book={book} />
      <div className="2xl:col-span-2">
        <CastCard book={book} />
      </div>
    </div>
  )
}

function AnchorCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const anchor = useAnchorActions(book.id)
  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("coloring.anchor.title")}</CardTitle>
        <CardDescription>{t("coloring.anchor.hint")}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <InlineJobStatus publicationId={book.id} types={["coloring.anchor"]} />
        <RevisionImage
          revisionId={book.anchor_revision_id}
          alt={t("coloring.anchor.title")}
          className="aspect-[3/4] w-full max-w-sm border"
          fallback={t("coloring.anchor.empty")}
        />
        <p className="text-muted-foreground text-xs">
          {t("coloring.anchor.preset", {
            preset: book.preset_name,
            layout: t(`coloring.layouts.${book.page_layout}`, book.page_layout),
          })}
        </p>
        <div className="flex flex-wrap gap-2">
          <JobButton publicationId={book.id} job="anchor" variant="default">
            {book.anchor_revision_id
              ? t("coloring.anchor.regenerate")
              : t("coloring.anchor.generate")}
          </JobButton>
          <FileButton
            label={t("coloring.anchor.upload")}
            onFile={(file) => anchor.mutate({ kind: "upload", file })}
          />
          {book.anchor_revision_id && (
            <Button variant="ghost" size="sm" onClick={() => anchor.mutate({ kind: "clear" })}>
              {t("coloring.anchor.clear")}
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}

function BibleCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const setBible = useSetBible(book.id)
  const bible = book.bible as Bible | null
  return (
    <Card id="bible" className="scroll-mt-24">
      <CardHeader>
        <CardTitle>{t("coloring.bible.title")}</CardTitle>
        <CardDescription>{t("coloring.bible.hint")}</CardDescription>
        <CardAction className="flex gap-2">
          <JobButton
            publicationId={book.id}
            job="bible"
            variant="default"
            disabled={!book.briefing_ready}
          >
            {bible ? t("coloring.bible.regenerate") : t("coloring.bible.generate")}
          </JobButton>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4 text-sm">
        <InlineJobStatus publicationId={book.id} types={["coloring.bible"]} />
        {!bible ? (
          <p className="text-muted-foreground">{t("coloring.bible.empty")}</p>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{bible.title}</span>
              {bible.locked && <Badge>{t("coloring.bible.locked")}</Badge>}
            </div>
            {bible.logline && <p>{bible.logline}</p>}
            {bible.summary && <p className="text-muted-foreground">{bible.summary}</p>}
            <dl className="grid gap-1 text-xs sm:grid-cols-2">
              {bible.tone && (
                <>
                  <dt className="font-semibold">{t("coloring.bible.tone")}</dt>
                  <dd>{bible.tone}</dd>
                </>
              )}
              {bible.moral && (
                <>
                  <dt className="font-semibold">{t("coloring.bible.moral")}</dt>
                  <dd>{bible.moral}</dd>
                </>
              )}
            </dl>
            {!!bible.world_rules?.length && (
              <div>
                <p className="font-semibold text-xs">{t("coloring.bible.world")}</p>
                <ul className="ml-4 list-disc text-muted-foreground">
                  {bible.world_rules.map((rule) => (
                    <li key={rule}>{rule}</li>
                  ))}
                </ul>
              </div>
            )}
            {!!bible.characters?.length && (
              <div>
                <p className="font-semibold text-xs">{t("coloring.bible.cast")}</p>
                <ul className="ml-4 list-disc text-muted-foreground">
                  {bible.characters.map((c) => (
                    <li key={c.name}>
                      <strong className="text-foreground">{c.name}</strong>
                      {c.role ? ` (${c.role})` : ""}: {c.look}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <Button
                size="sm"
                variant={bible.locked ? "outline" : "default"}
                onClick={() => setBible.mutate({ ...bible, locked: !bible.locked })}
              >
                {bible.locked ? t("coloring.bible.unlock") : t("coloring.bible.lock")}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setBible.mutate(null)}>
                {t("coloring.bible.clear")}
              </Button>
            </div>
            <p className="text-muted-foreground text-xs">{t("coloring.bible.lockHint")}</p>
          </>
        )}
      </CardContent>
    </Card>
  )
}

function CastCard({ book }: { book: ColoringBook }) {
  const { t } = useTranslation()
  const add = useAddCharacter(book.id)
  const [name, setName] = useState("")
  const [description, setDescription] = useState("")
  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!name.trim()) return
    add.mutate(
      { name, description },
      {
        onSuccess: () => {
          setName("")
          setDescription("")
        },
      },
    )
  }
  const missingSheets = book.characters.filter((c) => !c.sheet_revision_id).length
  return (
    <Card id="cast" className="scroll-mt-24">
      <CardHeader>
        <CardTitle>{t("coloring.cast.title")}</CardTitle>
        <CardDescription>{t("coloring.cast.hint")}</CardDescription>
        {missingSheets > 0 && (
          <CardAction>
            <JobButton
              publicationId={book.id}
              job="autopilot"
              payload={{ stop_after: "sheets", resume: true }}
              variant="default"
            >
              {t("coloring.hub.identity.castAction")}
            </JobButton>
          </CardAction>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <InlineJobStatus publicationId={book.id} types={["coloring.sheet", "coloring.autopilot"]} />
        {book.characters.length === 0 ? (
          <p className="text-muted-foreground text-sm">{t("coloring.cast.empty")}</p>
        ) : (
          <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {book.characters.map((c) => (
              <li key={c.id}>
                <CharacterCard book={book} character={c} />
              </li>
            ))}
          </ul>
        )}
        <form onSubmit={submit} className="border-t pt-4">
          <FieldGroup>
            <div className="grid gap-4 md:grid-cols-[16rem_minmax(0,1fr)_auto] md:items-end">
              <Field>
                <FieldLabel htmlFor="new-char-name">{t("coloring.cast.name")}</FieldLabel>
                <Input id="new-char-name" value={name} onChange={(e) => setName(e.target.value)} />
              </Field>
              <Field>
                <FieldLabel htmlFor="new-char-desc">{t("coloring.cast.description")}</FieldLabel>
                <Input
                  id="new-char-desc"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                />
              </Field>
              <Button type="submit" disabled={add.isPending || !name.trim()}>
                {t("coloring.cast.add")}
              </Button>
            </div>
          </FieldGroup>
        </form>
      </CardContent>
    </Card>
  )
}

function CharacterCard({ book, character }: { book: ColoringBook; character: ColoringCharacter }) {
  const { t } = useTranslation()
  const patch = usePatchCharacter(book.id)
  const remove = useDeleteCharacter(book.id)
  const upload = useUploadCharacterReference(book.id)
  const [description, setDescription] = useState(character.description)
  const dirty = description.trim() !== character.description
  return (
    <div className="flex h-full flex-col gap-3 border p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">{character.name}</span>
        <StatusBadge status={character.sheet_status} />
      </div>
      <RevisionImage
        revisionId={character.sheet_revision_id}
        alt={character.name}
        className="aspect-[3/2] w-full border"
        fallback={t("coloring.cast.noSheet")}
      />
      {character.error && <p className="text-destructive text-xs">{character.error}</p>}
      <Textarea
        value={description}
        rows={3}
        onChange={(e) => setDescription(e.target.value)}
        aria-label={t("coloring.cast.description")}
      />
      <div className="mt-auto flex flex-wrap items-center gap-2">
        {dirty && (
          <Button
            size="xs"
            onClick={() => patch.mutate({ characterId: character.id, description })}
          >
            {t("common.save")}
          </Button>
        )}
        <JobButton
          publicationId={book.id}
          job="sheet"
          payload={{ character_id: character.id }}
          size="xs"
          variant="default"
        >
          {character.sheet_revision_id
            ? t("coloring.cast.redoSheet")
            : t("coloring.cast.makeSheet")}
        </JobButton>
        <FileButton
          label={t("coloring.cast.reference")}
          size="xs"
          onFile={(file) => upload.mutate({ characterId: character.id, file })}
        />
        <Button size="xs" variant="ghost" onClick={() => remove.mutate(character.id)}>
          {t("common.delete")}
        </Button>
      </div>
      {character.upload_revision_id && (
        <p className="text-muted-foreground text-xs">{t("coloring.cast.hasReference")}</p>
      )}
    </div>
  )
}
