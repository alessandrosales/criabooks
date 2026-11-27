import { useQuery } from "@tanstack/react-query"
import { type FormEvent, useState } from "react"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import { Field, FieldGroup, FieldLabel } from "~/components/ui/field"
import { Input } from "~/components/ui/input"
import { Hub } from "~/features/hub/Hub"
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
    <Hub title={t("system.title")} lede={t("system.subtitle")} motionKey="system">
      <Card data-hub-card tone="cream" size="sm">
        <CardHeader>
          <CardTitle>{t("system.api")}</CardTitle>
        </CardHeader>
        <CardContent>
          <Badge variant={health.isSuccess ? "secondary" : "destructive"}>
            {health.isSuccess ? t("system.apiOk") : t("system.apiDown")}
          </Badge>
        </CardContent>
      </Card>
      <Card data-hub-card tone="cream" size="sm">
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
      <Card data-hub-card tone="surface" size="sm" className="md:col-span-2 xl:col-span-3">
        <CardContent>
          <JobsPanel />
        </CardContent>
      </Card>
    </Hub>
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
    <Card data-hub-card tone="deep" size="sm">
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
