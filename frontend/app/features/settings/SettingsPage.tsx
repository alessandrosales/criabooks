import { useQuery } from "@tanstack/react-query"
import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "~/components/ui/item"
import { AiModelForm, CodexConnect } from "~/features/ai/AiSettingsPanel"
import { aiKeys } from "~/features/ai/queries"
import { Hub } from "~/features/hub/Hub"
import { api, unwrap } from "~/lib/api/client"

export function SettingsPage() {
  const { t } = useTranslation()
  const providers = useQuery({
    queryKey: aiKeys.providers,
    queryFn: () => unwrap(api.GET("/api/providers")),
  })
  return (
    <Hub title={t("settings.title")} lede={t("settings.subtitle")} motionKey="settings">
      <AiCard />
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

function AiCard() {
  const { t } = useTranslation()
  return (
    <Card data-hub-card tone="mint">
      <CardHeader>
        <CardTitle>{t("ai.title")}</CardTitle>
        <CardDescription>{t("ai.description")}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-5">
        <CodexConnect />
        <AiModelForm />
      </CardContent>
    </Card>
  )
}
