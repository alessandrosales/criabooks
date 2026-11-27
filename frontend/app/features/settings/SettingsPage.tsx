import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useTranslation } from "react-i18next"
import { toast } from "sonner"

import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "~/components/ui/item"
import { Hub } from "~/features/hub/Hub"
import { api, unwrap } from "~/lib/api/client"
import { cn } from "~/lib/utils"

const keys = { providers: ["providers"] as const, codex: ["providers", "codex"] as const }

export function SettingsPage() {
  const { t } = useTranslation()
  const providers = useQuery({
    queryKey: keys.providers,
    queryFn: () => unwrap(api.GET("/api/providers")),
  })
  return (
    <Hub title={t("settings.title")} lede={t("settings.subtitle")} motionKey="settings">
      <CodexCard />
      <Card data-hub-card tone="cream" className="xl:col-span-2">
        <CardHeader>
          <CardTitle>{t("settings.providers")}</CardTitle>
          <CardDescription>{t("settings.providersHint")}</CardDescription>
        </CardHeader>
        <CardContent>
          <ItemGroup className="gap-2">
            {providers.data?.map((p) => (
              <Item key={p.name} variant="outline" size="sm">
                <ItemContent>
                  <ItemTitle>{p.label}</ItemTitle>
                  <ItemDescription>{p.detail}</ItemDescription>
                </ItemContent>
                <ItemActions>
                  <Badge variant={p.ready ? "default" : "outline"}>
                    {p.ready ? t("settings.ready") : t("settings.notReady")}
                  </Badge>
                </ItemActions>
              </Item>
            ))}
          </ItemGroup>
        </CardContent>
      </Card>
    </Hub>
  )
}

function CodexCard() {
  const { t } = useTranslation()
  const qc = useQueryClient()
  const status = useQuery({
    queryKey: keys.codex,
    queryFn: () => unwrap(api.GET("/api/providers/codex")),
    // While the device-code login is pending, poll until the user authorizes.
    refetchInterval: (query) => (query.state.data?.pending ? 2000 : false),
  })
  const action = useMutation({
    mutationFn: (kind: "login" | "logout") =>
      kind === "login"
        ? unwrap(api.POST("/api/providers/codex/login"))
        : unwrap(api.POST("/api/providers/codex/logout")),
    onSuccess: (data) => {
      qc.setQueryData(keys.codex, data)
      void qc.invalidateQueries({ queryKey: keys.providers })
    },
    onError: (e: Error) => toast.error(e.message),
  })
  const s = status.data
  if (s && !s.enabled) return null
  return (
    <Card data-hub-card tone="mint">
      <CardHeader>
        <CardTitle>{t("settings.codex.title")}</CardTitle>
        <CardDescription>{t("settings.codex.hint")}</CardDescription>
        <CardAction>
          {s && (
            <Badge variant={s.connected ? "default" : "outline"}>
              {s.connected ? t("settings.codex.connected") : t("settings.codex.disconnected")}
            </Badge>
          )}
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4 text-sm">
        {s?.pending && (
          <div className="flex flex-col gap-2 border p-4">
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
            <code className="w-fit border bg-muted px-3 py-2 font-mono text-lg tracking-widest">
              {s.user_code ?? "…"}
            </code>
            <p className="text-muted-foreground text-xs">{t("settings.codex.waiting")}</p>
          </div>
        )}
        {s?.error && <p className="text-destructive">{s.error}</p>}
        <div className="flex gap-2">
          {s?.connected ? (
            <Button variant="outline" onClick={() => action.mutate("logout")}>
              {t("settings.codex.logout")}
            </Button>
          ) : (
            <Button
              onClick={() => action.mutate("login")}
              disabled={s?.pending || action.isPending}
            >
              {t("settings.codex.login")}
            </Button>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
