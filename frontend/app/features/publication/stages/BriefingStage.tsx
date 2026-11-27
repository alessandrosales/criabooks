import { useTranslation } from "react-i18next"
import { useOutletContext } from "react-router"
import { toast } from "sonner"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import { useKindSchemas } from "~/features/kinds/queries"
import type { JsonSchema } from "~/features/kinds/schema-form/json-schema"
import { SchemaForm } from "~/features/kinds/schema-form/SchemaForm"
import { QueryState } from "~/features/shell/QueryState"
import type { PublicationContext } from "../PublicationLayout"
import { useSetBriefing, useSetSettings } from "../queries"

export function BriefingStage() {
  const { t } = useTranslation()
  const { publication } = useOutletContext<PublicationContext>()
  const schemas = useKindSchemas(publication.kind)
  const setBriefing = useSetBriefing(publication.id)
  const setSettings = useSetSettings(publication.id)

  return (
    <QueryState
      isPending={schemas.isPending}
      error={schemas.error}
      onRetry={() => void schemas.refetch()}
    >
      {schemas.data && (
        <div className="flex flex-col gap-6">
          <Card>
            <CardHeader>
              <CardTitle>{t("briefing.title")}</CardTitle>
              <CardDescription>{t("briefing.description")}</CardDescription>
            </CardHeader>
            <CardContent>
              <SchemaForm
                idPrefix="briefing"
                schema={schemas.data.briefing as JsonSchema}
                value={publication.briefing}
                onSubmit={(data) =>
                  setBriefing.mutateAsync(data).then(() => toast.success(t("briefing.saved")))
                }
              />
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>{t("briefing.settingsTitle")}</CardTitle>
              <CardDescription>{t("briefing.settingsDescription")}</CardDescription>
            </CardHeader>
            <CardContent>
              <SchemaForm
                idPrefix="settings"
                schema={schemas.data.settings as JsonSchema}
                value={publication.settings}
                onSubmit={(data) =>
                  setSettings
                    .mutateAsync(data)
                    .then(() => toast.success(t("briefing.settingsSaved")))
                }
              />
            </CardContent>
          </Card>
        </div>
      )}
    </QueryState>
  )
}
