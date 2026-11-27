import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useOutletContext } from "react-router"
import { toast } from "sonner"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { Card, CardContent } from "~/components/ui/card"
import { Hub, HubCard, PHOTOS, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { useKindSchemas } from "~/features/kinds/queries"
import type { JsonSchema } from "~/features/kinds/schema-form/json-schema"
import { SchemaForm } from "~/features/kinds/schema-form/SchemaForm"
import { QueryState } from "~/features/shell/QueryState"
import type { PublicationContext } from "../PublicationLayout"
import { useSetBriefing, useSetSettings, useSuggestBriefing } from "../queries"

type BriefingView = "hub" | "briefing" | "settings"

export function BriefingStage() {
  const { t } = useTranslation()
  const { publication, stages, stageIndex } = useOutletContext<PublicationContext>()
  const schemas = useKindSchemas(publication.kind)
  const setBriefing = useSetBriefing(publication.id)
  const suggestBriefing = useSuggestBriefing(publication.id)
  const setSettings = useSetSettings(publication.id)
  const [view, setView] = useState<BriefingView>("hub")

  const saved = publication.briefing !== null
  const nextStage = stages[stageIndex + 1]

  if (view === "briefing") {
    return (
      <div className="flex flex-col gap-6">
        <StepBackBar
          title={t("briefing.title")}
          subtitle={t("briefing.description")}
          onBack={() => setView("hub")}
        />
        <QueryState
          isPending={schemas.isPending}
          error={schemas.error}
          onRetry={() => void schemas.refetch()}
        >
          {schemas.data && (
            <Card tone="surface">
              <CardContent className="pt-2">
                <SchemaForm
                  idPrefix="briefing"
                  schema={schemas.data.briefing as JsonSchema}
                  value={publication.briefing}
                  onSuggest={(field, current) =>
                    suggestBriefing.mutateAsync({ field, current }).then((res) => res.suggestions)
                  }
                  onSubmit={(data) =>
                    setBriefing.mutateAsync(data).then(() => {
                      toast.success(t("briefing.saved"))
                      setView("hub")
                    })
                  }
                />
              </CardContent>
            </Card>
          )}
        </QueryState>
      </div>
    )
  }

  if (view === "settings") {
    return (
      <div className="flex flex-col gap-6">
        <StepBackBar
          title={t("briefing.settingsTitle")}
          subtitle={t("briefing.settingsDescription")}
          onBack={() => setView("hub")}
        />
        <QueryState
          isPending={schemas.isPending}
          error={schemas.error}
          onRetry={() => void schemas.refetch()}
        >
          {schemas.data && (
            <Card tone="surface">
              <CardContent className="pt-2">
                <SchemaForm
                  idPrefix="settings"
                  schema={schemas.data.settings as JsonSchema}
                  value={publication.settings}
                  onSubmit={(data) =>
                    setSettings.mutateAsync(data).then(() => {
                      toast.success(t("briefing.settingsSaved"))
                      setView("hub")
                    })
                  }
                />
              </CardContent>
            </Card>
          )}
        </QueryState>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-10">
      <Hub
        title={t("briefing.hub.title")}
        lede={t("briefing.hub.lede")}
        next={t("coloring.hub.nextMove")}
        motionKey="briefing"
      >
        <HubCard
          featured
          tone="mint"
          photo={PHOTOS.pencil}
          status={saved ? <Badge variant="secondary">{t("common.saved")}</Badge> : undefined}
          title={saved ? t("briefing.hub.doneTitle") : t("briefing.hub.fillTitle")}
          actions={
            <Button type="button" onClick={() => setView("briefing")}>
              {saved ? t("briefing.hub.doneAction") : t("briefing.hub.fillAction")}
              <Arrow />
            </Button>
          }
        >
          {saved ? t("briefing.hub.doneBody") : t("briefing.hub.fillBody")}
        </HubCard>
        <HubCard
          tone="cream"
          title={t("briefing.settingsTitle")}
          actions={
            <Button type="button" variant="outline" size="sm" onClick={() => setView("settings")}>
              {t("briefing.hub.settingsAction")}
            </Button>
          }
        >
          {t("briefing.hub.settingsBody")}
        </HubCard>
      </Hub>

      {nextStage && (
        <StepFooterNav
          next={{
            to: `/p/${publication.id}/${nextStage}`,
            label: t("briefing.hub.nextAction", { stage: t(`stages.${nextStage}`) }),
            disabled: !saved,
          }}
        />
      )}
    </div>
  )
}
