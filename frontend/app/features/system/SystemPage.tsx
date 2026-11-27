import { useQuery } from "@tanstack/react-query"
import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { JobsPanel } from "~/features/jobs/JobsPanel"
import { useEnqueueJob } from "~/features/jobs/queries"
import { useKinds } from "~/features/kinds/queries"
import { api, unwrap } from "~/lib/api/client"

export function SystemPage() {
  const { t } = useTranslation()
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => unwrap(api.GET("/health")),
    refetchInterval: 10_000,
    retry: false,
  })
  const kinds = useKinds()

  return (
    <main className="flex flex-col gap-8">
      <div>
        <h1 className="font-heading font-semibold text-2xl tracking-tight">{t("system.title")}</h1>
        <p className="text-muted-foreground text-sm">{t("system.subtitle")}</p>
      </div>
      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        <Card size="sm">
          <CardHeader>
            <CardTitle>{t("system.api")}</CardTitle>
          </CardHeader>
          <CardContent>
            <Badge variant={health.isSuccess ? "secondary" : "destructive"}>
              {health.isSuccess ? t("system.apiOk") : t("system.apiDown")}
            </Badge>
          </CardContent>
        </Card>
        <Card size="sm">
          <CardHeader>
            <CardTitle>{t("system.kinds")}</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-wrap gap-2">
              {kinds.data?.map((k) => (
                <li key={k.key}>
                  <Badge variant="outline">{k.label}</Badge>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
        <DiagnosticsCard />
        <Card size="sm" className="md:col-span-2 xl:col-span-3">
          <CardContent>
            <JobsPanel />
          </CardContent>
        </Card>
      </div>
    </main>
  )
}

function DiagnosticsCard() {
  const { t } = useTranslation()
  const enqueue = useEnqueueJob()
  const [steps, setSteps] = useState("10")
  const [delay, setDelay] = useState("500")

  const submit = (event: FormEvent) => {
    event.preventDefault()
    enqueue.mutate(
      { type: "diagnostics.tick", payload: { steps: Number(steps), delay_ms: Number(delay) } },
      {
        onSuccess: () => toast.success(t("system.queued")),
        onError: (e) => toast.error(e.message),
      },
    )
  }

  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle>{t("system.diagnostics")}</CardTitle>
        <CardDescription>{t("system.diagnosticsHint")}</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={submit}>
          <FieldGroup>
            <div className="grid grid-cols-2 gap-4">
              <Field>
                <FieldLabel htmlFor="steps">{t("system.steps")}</FieldLabel>
                <Input
                  id="steps"
                  inputMode="numeric"
                  value={steps}
                  onChange={(e) => setSteps(e.target.value)}
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="delay">{t("system.delay")}</FieldLabel>
                <Input
                  id="delay"
                  inputMode="numeric"
                  value={delay}
                  onChange={(e) => setDelay(e.target.value)}
                />
              </Field>
            </div>
            <Button type="submit" disabled={enqueue.isPending} className="w-fit">
              {t("system.run")}
            </Button>
          </FieldGroup>
        </form>
      </CardContent>
    </Card>
  )
}
