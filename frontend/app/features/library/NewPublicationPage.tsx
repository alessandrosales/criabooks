import { Loading03Icon, SparklesIcon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type FormEvent, useRef, useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate } from "react-router"
import { toast } from "sonner"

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
import { KIND_PHOTO, KindPicker } from "./KindPicker"
import { useCreatePublication, useSuggestTitle } from "./queries"

const LANGUAGES = ["pt-BR", "pt-PT", "en", "es", "fr", "it", "de", "ja"] as const

export function NewPublicationPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const kinds = useKinds()
  const create = useCreatePublication()
  const suggestTitle = useSuggestTitle()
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
            <KindPicker kinds={kinds.data ?? []} value={kind} onChange={setKind} />
            <div className="sticky bottom-0 z-20 -mx-4 flex items-center justify-between gap-3 border-t border-border bg-paper/95 px-4 py-4 backdrop-blur-sm sm:-mx-6 sm:px-6">
              <div className="flex items-center gap-3">
                <Button size="lg" disabled={!kind} onClick={() => setStep(2)}>
                  {t("create.next")}
                  <Arrow />
                </Button>
                {chosen ? (
                  <span className="text-sm font-medium text-ink">{chosen.label}</span>
                ) : (
                  <span className="text-ink-muted text-sm">{t("create.pickKind")}</span>
                )}
              </div>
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
                    <div className="flex items-center justify-between gap-2">
                      <FieldLabel htmlFor="title">{t("create.name")}</FieldLabel>
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        disabled={suggestTitle.isPending || !kind}
                        onClick={() =>
                          suggestTitle.mutate(
                            { kind, language, current_title: title },
                            {
                              onSuccess: (res) => {
                                setTitle(res.title)
                                setErrors(({ title: _cleared, ...rest }) => rest)
                                toast.success(t("create.titleSuggested"))
                              },
                              onError: (error) => {
                                toast.error(
                                  error instanceof Error ? error.message : t("common.error"),
                                )
                              },
                            },
                          )
                        }
                        className="h-6 gap-1 px-2 text-xs text-deep hover:bg-mint-soft"
                      >
                        <HugeiconsIcon
                          icon={suggestTitle.isPending ? Loading03Icon : SparklesIcon}
                          size={13}
                          strokeWidth={1.9}
                          className={suggestTitle.isPending ? "animate-spin" : undefined}
                          aria-hidden
                        />
                        {suggestTitle.isPending
                          ? t("create.suggestingTitle")
                          : t("create.suggestTitle")}
                      </Button>
                    </div>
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
