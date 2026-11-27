import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useNavigate } from "react-router"

import { Button, buttonVariants } from "~/components/ui/button"
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
  FieldTitle,
} from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { RadioGroup, RadioGroupItem } from "~/components/ui/radio-group"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { useKinds } from "~/features/kinds/queries"
import { issuesByField } from "~/features/kinds/schema-form/json-schema"
import { QueryState } from "~/features/shell/QueryState"
import { ApiError } from "~/lib/api/client"
import { useCreatePublication } from "./queries"

const LANGUAGES = ["pt-BR", "pt-PT", "en", "es", "fr", "it", "de", "ja"] as const

export function NewPublicationPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const kinds = useKinds()
  const create = useCreatePublication()
  const [kind, setKind] = useState("")
  const [title, setTitle] = useState("")
  const [language, setLanguage] = useState<string>("pt-BR")
  const [errors, setErrors] = useState<Record<string, string>>({})
  const languages = LANGUAGES.map((code) => ({ value: code, label: t(`create.languages.${code}`) }))

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (!kind) {
      setErrors({ kind: t("create.pickKind") })
      return
    }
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
    <main className="flex flex-col gap-8">
      <h1 className="font-heading font-semibold text-2xl tracking-tight">{t("create.title")}</h1>
      <QueryState
        isPending={kinds.isPending}
        error={kinds.error}
        onRetry={() => void kinds.refetch()}
      >
        <form onSubmit={submit} noValidate>
          <FieldGroup>
            <FieldSet data-invalid={Boolean(errors.kind)}>
              <FieldLegend>{t("create.kind")}</FieldLegend>
              <FieldDescription>{t("create.kindHint")}</FieldDescription>
              <RadioGroup
                value={kind}
                onValueChange={(value) => {
                  setKind(String(value))
                  setErrors(({ kind: _cleared, ...rest }) => rest)
                }}
                className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4"
              >
                {kinds.data?.map((k) => (
                  <FieldLabel key={k.key} htmlFor={`kind-${k.key}`}>
                    <Field orientation="horizontal">
                      <FieldContent>
                        <FieldTitle>{k.label}</FieldTitle>
                        <FieldDescription>{k.description}</FieldDescription>
                      </FieldContent>
                      <RadioGroupItem id={`kind-${k.key}`} value={k.key} />
                    </Field>
                  </FieldLabel>
                ))}
              </RadioGroup>
              {errors.kind && <FieldError>{errors.kind}</FieldError>}
            </FieldSet>
            <FieldSet>
              <FieldLegend>{t("create.details")}</FieldLegend>
              <div className="grid gap-6 md:grid-cols-[minmax(0,1fr)_18rem]">
                <Field data-invalid={Boolean(errors.title)}>
                  <FieldLabel htmlFor="title">{t("create.name")}</FieldLabel>
                  <Input
                    id="title"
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
                    onValueChange={(value) => setLanguage(String(value ?? "pt-BR"))}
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
              </div>
            </FieldSet>
            {errors.form && <FieldError>{errors.form}</FieldError>}
            <Field orientation="horizontal">
              <Button type="submit" disabled={create.isPending}>
                {create.isPending ? t("common.saving") : t("create.submit")}
              </Button>
              <Link to="/" className={buttonVariants({ variant: "ghost" })}>
                {t("common.cancel")}
              </Link>
            </Field>
          </FieldGroup>
        </form>
      </QueryState>
    </main>
  )
}
