import { useEffect, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "~/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "~/components/ui/select"
import { cn } from "~/lib/utils"
import { useAiSettings, useCodexAction, useCodexStatus, useSaveAiSettings } from "./queries"

type ProviderName = "" | "codex" | "openai" | "gemini"

/** ChatGPT plan login: device code, then the page updates by itself. */
export function CodexConnect() {
  const { t } = useTranslation()
  const status = useCodexStatus()
  const action = useCodexAction()
  const s = status.data
  if (s && !s.enabled) return null
  return (
    <section className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-3">
        <div className="flex flex-col gap-0.5">
          <h3 className="font-heading text-sm font-semibold text-ink">
            {t("settings.codex.title")}
          </h3>
          <p className="text-xs text-ink-soft">{t("settings.codex.hint")}</p>
        </div>
        {s && (
          <Badge variant={s.connected ? "default" : "outline"} className="shrink-0">
            {s.connected ? t("settings.codex.connected") : t("settings.codex.disconnected")}
          </Badge>
        )}
      </div>
      {s?.pending && (
        <div className="flex flex-col gap-2 rounded-lg border p-3 text-sm">
          <p>{t("settings.codex.step1")}</p>
          {s.verification_url && (
            <a
              href={s.verification_url}
              target="_blank"
              rel="noreferrer"
              className={cn(buttonVariants({ variant: "outline", size: "sm" }), "w-fit")}
            >
              {t("settings.codex.open")}
            </a>
          )}
          <p>{t("settings.codex.step2")}</p>
          <code className="w-fit rounded border bg-muted px-3 py-2 font-mono text-lg tracking-widest">
            {s.user_code ?? "…"}
          </code>
          <p className="text-muted-foreground text-xs">{t("settings.codex.waiting")}</p>
        </div>
      )}
      {s?.error && <p className="text-destructive text-sm">{s.error}</p>}
      <div>
        {s?.connected ? (
          <Button variant="outline" size="sm" onClick={() => action.mutate("logout")}>
            {t("settings.codex.logout")}
          </Button>
        ) : (
          <Button
            size="sm"
            onClick={() => action.mutate("login")}
            disabled={s?.pending || action.isPending}
          >
            {t("settings.codex.login")}
          </Button>
        )}
      </div>
    </section>
  )
}

/** The provider and model every book uses. */
export function AiModelForm({ onSaved }: { onSaved?: () => void }) {
  const { t } = useTranslation()
  const settings = useAiSettings()
  const save = useSaveAiSettings()
  const [provider, setProvider] = useState<ProviderName>("")
  const [model, setModel] = useState("")
  useEffect(() => {
    if (settings.data) {
      setProvider(settings.data.provider as ProviderName)
      setModel(settings.data.model)
    }
  }, [settings.data])

  const providers = settings.data?.providers ?? []
  const providerItems = [
    { value: "", label: t("ai.auto") },
    ...providers.map((p) => ({
      value: p.name,
      label: p.ready ? p.label : `${p.label} · ${t("settings.notReady").toLowerCase()}`,
    })),
  ]
  const chosen = providers.find((p) => p.name === provider)
  const modelItems = chosen?.models ?? []
  const dirty =
    settings.data !== undefined &&
    (provider !== settings.data.provider || model !== settings.data.model)

  return (
    <FieldGroup className="gap-4">
      <Field>
        <FieldLabel htmlFor="ai-provider">{t("ai.provider")}</FieldLabel>
        <Select
          value={provider}
          items={providerItems}
          onValueChange={(next) => {
            setProvider(String(next ?? "") as ProviderName)
            setModel("")
          }}
        >
          <SelectTrigger id="ai-provider" className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {providerItems.map((item) => (
              <SelectItem key={item.value} value={item.value}>
                {item.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <FieldDescription>{provider ? (chosen?.detail ?? "") : t("ai.autoHint")}</FieldDescription>
      </Field>
      {provider && (
        <Field>
          <FieldLabel htmlFor="ai-model">{t("ai.model")}</FieldLabel>
          <Select
            value={model}
            items={modelItems}
            onValueChange={(next) => setModel(String(next ?? ""))}
          >
            <SelectTrigger id="ai-model" className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {modelItems.map((item) => (
                <SelectItem key={item.value} value={item.value}>
                  {item.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <FieldDescription>{t("ai.modelHint")}</FieldDescription>
        </Field>
      )}
      <div className="flex justify-end">
        <Button
          size="sm"
          disabled={!dirty || save.isPending}
          onClick={() =>
            save.mutate(
              { provider, model },
              {
                onSuccess: () => {
                  toast.success(t("ai.saved"))
                  onSaved?.()
                },
                onError: (e) => toast.error(e.message),
              },
            )
          }
        >
          {save.isPending ? t("common.saving") : t("common.save")}
        </Button>
      </div>
    </FieldGroup>
  )
}
