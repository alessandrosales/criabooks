import { useTranslation } from "react-i18next"

import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "~/components/ui/empty"
import { STAGE_PHASE } from "../stages"

export function ComingSoonStage({ stage }: { stage: string }) {
  const { t } = useTranslation()
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyTitle>{t("stages.comingTitle")}</EmptyTitle>
        <EmptyDescription>
          {t("stages.comingBody", {
            stage: t(`stages.${stage}`),
            phase: STAGE_PHASE[stage] ?? "?",
          })}
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  )
}
