import { type FormEvent, useRef, useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { Field, FieldError, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { RadioGroup, RadioGroupItem } from "~/components/ui/radio-group"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { PHOTOS } from "~/features/hub/Hub"
import { useHubEntrance } from "~/features/hub/motion"
import { useKinds } from "~/features/kinds/queries"
import { issuesByField } from "~/features/kinds/schema-form/json-schema"
import { QueryState } from "~/features/shell/QueryState"
import { ApiError } from "~/lib/api/client"
import { cn } from "~/lib/utils"
import { useCreatePublication } from "./queries"

const LANGUAGES = ["pt-BR", "pt-PT", "en", "es", "fr", "it", "de", "ja"] as const
const KIND_PHOTO: Record<string, string> = {
  coloring_book: PHOTOS.shavings,
  word_search: PHOTOS.letterpress,
  crossword: PHOTOS.typecase,
  maze: PHOTOS.sketchbook,
  dot_to_dot: PHOTOS.shavings,
  sudoku: PHOTOS.typecase,
  cryptogram: PHOTOS.letterpress,
  activity_book: PHOTOS.printStudio,
  manga: PHOTOS.sketchbook,
  webtoon: PHOTOS.shavings,
  comic: PHOTOS.printStudio,
  prose_book: PHOTOS.paper,
}

export function NewPublicationPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const kinds = useKinds()
  const create = useCreatePublication()
  const [step, setStep] = useState<1 | 2>(1)
  const [kind, setKind] = useState("")
  const [title, setTitle] = useState("")
  const [language, setLanguage] = useState<string>("pt-BR")
  const [errors, setErrors] = useState<Record<string, string>>({})
  const languages = LANGUAGES.map((code) => ({ value: code, label: t(`create.languages.${code}`) }))
  const chosen = kinds.data?.find((k) => k.key === kind)
  const ref = useRef<HTMLElement>(null)
  useHubEntrance(ref, `${step}-${kinds.isSuccess}`)

  const submit = (event: FormEvent) => {
    event.preventDefault()
    create.mutate(
      { kind, title, language },
      {
        onSuccess: (pub) => navigate(`/p/${pub.id}/briefing`),
        onError: (error) =>
          setErrors(
            error instanceof ApiError && error.issues.length
              ? issuesByField(error.issues).fields
              : { form: error.message },
          ),
      },
    )
  }

  return (
    <section ref={ref} className="flex flex-col gap-8">
      <header className="flex flex-col gap-3">
        <div data-hub-lede>
          <Badge variant="outline">{t("create.step", { step, total: 2 })}</Badge>
        </div>
        <h1 className="font-heading text-3xl leading-[1.1] font-semibold tracking-[-0.025em] text-ink sm:text-4xl">
          <span className="block overflow-hidden pb-[0.04em]">
            <span data-hub-line className="block">
              {t("create.title")}
            </span>
          </span>
        </h1>
        <p data-hub-lede className="max-w-2xl text-base leading-relaxed text-ink-soft">
          {step === 1 ? t("create.lede1") : t("create.lede2")}
        </p>
      </header>

      <QueryState
        isPending={kinds.isPending}
        error={kinds.error}
        onRetry={() => void kinds.refetch()}
      >
        {step === 1 ? (
          <div className="flex flex-col gap-6">
            <RadioGroup
              value={kind}
              onValueChange={(v) => setKind(String(v))}
              aria-label={t("create.kind")}
              className="grid gap-4 md:grid-cols-2 xl:grid-cols-3"
            >
              {kinds.data?.map((k) => {
                const selected = kind === k.key
                return (
                  <label
                    key={k.key}
                    htmlFor={`kind-${k.key}`}
                    data-hub-card
                    className="group/card block cursor-pointer"
                  >
                    <Card
                      tone={selected ? "mint" : "cream"}
                      className="h-full gap-5 py-0 transition-transform duration-300 group-hover/card:-translate-y-0.5"
                    >
                      <div className="aspect-[16/10] overflow-hidden">
                        <img
                          src={KIND_PHOTO[k.key] ?? PHOTOS.paper}
                          alt=""
                          loading="lazy"
                          className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
                        />
                      </div>
                      <CardHeader className="pb-(--card-spacing)">
                        <div className="flex items-start justify-between gap-3">
                          <CardTitle className="text-xl">{k.label}</CardTitle>
                          <RadioGroupItem id={`kind-${k.key}`} value={k.key} className="mt-1" />
                        </div>
                        <CardDescription>{k.description}</CardDescription>
                      </CardHeader>
                    </Card>
                  </label>
                )
              })}
            </RadioGroup>
            <div className="flex items-center gap-3">
              <Button size="lg" disabled={!kind} onClick={() => setStep(2)}>
                {t("create.next")}
                <Arrow />
              </Button>
              {!kind && <span className="text-ink-muted text-sm">{t("create.pickKind")}</span>}
            </div>
          </div>
        ) : (
          <form
            onSubmit={submit}
            noValidate
            className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,22rem)]"
          >
            <Card data-hub-card tone="surface" className="notch">
              <CardHeader>
                <CardTitle className="text-xl">{t("create.details")}</CardTitle>
                <CardDescription>{t("create.detailsHint")}</CardDescription>
              </CardHeader>
              <CardContent>
                <FieldGroup>
                  <Field data-invalid={Boolean(errors.title)}>
                    <FieldLabel htmlFor="title">{t("create.name")}</FieldLabel>
                    <Input
                      id="title"
                      autoFocus
                      value={title}
                      placeholder={t("create.namePlaceholder")}
                      aria-invalid={Boolean(errors.title)}
                      onChange={(e) => setTitle(e.target.value)}
                    />
                    {errors.title && <FieldError>{errors.title}</FieldError>}
                  </Field>
                  <Field data-invalid={Boolean(errors.language)}>
                    <FieldLabel htmlFor="language">{t("create.language")}</FieldLabel>
                    <Select
                      value={language}
                      items={languages}
                      onValueChange={(v) => setLanguage(String(v ?? "pt-BR"))}
                    >
                      <SelectTrigger id="language" className="w-full">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {languages.map((l) => (
                          <SelectItem key={l.value} value={l.value}>
                            {l.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {errors.language && <FieldError>{errors.language}</FieldError>}
                  </Field>
                  {errors.form && <FieldError>{errors.form}</FieldError>}
                </FieldGroup>
              </CardContent>
              <CardFooter className="flex flex-wrap gap-2">
                <Button type="submit" size="lg" disabled={create.isPending || !title.trim()}>
                  {create.isPending ? t("common.saving") : t("create.submit")}
                  <Arrow />
                </Button>
                <Button type="button" variant="ghost" onClick={() => setStep(1)}>
                  {t("create.back")}
                </Button>
              </CardFooter>
            </Card>
            {chosen && (
              <Card data-hub-card tone="deep" className="gap-4 py-0">
                <div className="aspect-[4/3] overflow-hidden">
                  <img
                    src={KIND_PHOTO[chosen.key] ?? PHOTOS.paper}
                    alt=""
                    className="h-full w-full object-cover"
                  />
                </div>
                <CardHeader className="pb-(--card-spacing)">
                  <CardTitle className="text-xl">{chosen.label}</CardTitle>
                  <CardDescription>
                    {t("create.stages", { count: chosen.stages.length })}
                  </CardDescription>
                  <ol className={cn("mt-3 flex flex-wrap gap-1.5")}>
                    {chosen.stages.map((s, i) => (
                      <li key={s}>
                        <Badge variant="outline">
                          {i + 1}. {t(`stages.${s}`)}
                        </Badge>
                      </li>
                    ))}
                  </ol>
                </CardHeader>
              </Card>
            )}
          </form>
        )}
      </QueryState>
    </section>
  )
}
