import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Link, useOutletContext } from "react-router"
import { toast } from "sonner"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { Card, CardContent } from "~/components/ui/card"
import { Hub, HubCard, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { useKindSchemas } from "~/features/kinds/queries"
import type { JsonSchema } from "~/features/kinds/schema-form/json-schema"
import { SchemaForm } from "~/features/kinds/schema-form/SchemaForm"
import { QueryState } from "~/features/shell/QueryState"
import { KIND_STEP, type PublicationContext } from "../PublicationLayout"
import {
  useSetBriefing,
  useSetSettings,
  useSuggestBriefing,
  useSuggestSettings,
  useTranslateTexts,
} from "../queries"

type BriefingView = "hub" | "briefing" | "settings"

export function BriefingStage() {
  const { t } = useTranslation()
  const { publication, stages, stageIndex } = useOutletContext<PublicationContext>()
  const schemas = useKindSchemas(publication.kind)
  const setBriefing = useSetBriefing(publication.id)
  const suggestBriefing = useSuggestBriefing(publication.id)
  const setSettings = useSetSettings(publication.id)
  const suggestSettings = useSuggestSettings(publication.id)
  const translateTexts = useTranslateTexts(publication.id)
  const [view, setView] = useState<BriefingView>("hub")

  const saved = publication.briefing !== null
  const hasSettings = Object.keys(publication.settings ?? {}).length > 0
  const nextStage = stages[stageIndex + 1]
  const status = (text: string) => <Badge variant="outline">{text}</Badge>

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
                  onSuggest={(field, current) => suggestBriefing.mutateAsync({ field, current })}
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
                  suggestMarkedOnly
                  onSuggest={(field, current) => suggestSettings.mutateAsync({ field, current })}
                  onTranslate={
                    publication.language.toLowerCase().startsWith("pt")
                      ? undefined
                      : (texts) => translateTexts.mutateAsync(texts)
                  }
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
    <div className="flex flex-col gap-8">
      <Hub
        title={t("briefing.hub.title")}
        lede={t("briefing.hub.lede")}
        next={t("coloring.hub.nextMove")}
        motionKey="briefing"
      >
        <HubCard
          step={1}
          done={saved}
          tone={saved ? "cream" : "mint"}
          title={t("briefing.hub.ideaTitle")}
          status={status(saved ? t("common.saved") : t("briefing.hub.pending"))}
          actions={
            <Button
              type="button"
              size="sm"
              variant={saved ? "outline" : "default"}
              onClick={() => setView("briefing")}
            >
              {saved ? t("briefing.hub.doneAction") : t("briefing.hub.fillAction")}
              <Arrow />
            </Button>
          }
        >
          {saved ? t("briefing.hub.doneBody") : t("briefing.hub.fillBody")}
        </HubCard>
        <HubCard
          step={2}
          done={hasSettings}
          tone="cream"
          title={t("briefing.settingsTitle")}
          status={status(hasSettings ? t("common.saved") : t("briefing.hub.optional"))}
          actions={
            <Button type="button" variant="outline" size="sm" onClick={() => setView("settings")}>
              {t("briefing.hub.settingsAction")}
              <Arrow />
            </Button>
          }
        >
          {t("briefing.hub.settingsBody")}
        </HubCard>
        {saved && nextStage && (
          <HubCard
            step={3}
            tone="deep"
            title={t("briefing.hub.nextTitle", { stage: t(`stages.${nextStage}`) })}
            status={status(t("briefing.hub.ready"))}
            actions={
              <Link
                to={`/p/${publication.id}/${nextStage}`}
                className={buttonVariants({ variant: "default", size: "sm" })}
              >
                {t("briefing.hub.nextAction", { stage: t(`stages.${nextStage}`) })}
                <Arrow />
              </Link>
            }
          >
            {t("briefing.hub.nextBody")}
          </HubCard>
        )}
      </Hub>

      {nextStage && (
        <StepFooterNav
          prev={{
            to: `/p/${publication.id}/${KIND_STEP}`,
            label: t("kindStage.back"),
          }}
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
