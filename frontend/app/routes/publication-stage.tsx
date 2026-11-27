import { Trans } from "react-i18next"
import { Navigate, useOutletContext, useParams } from "react-router"

import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { BriefingStage } from "~/features/publication/stages/BriefingStage"
import { ComingSoonStage } from "~/features/publication/stages/ComingSoonStage"
import type { RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = {
  crumbs: (match) => [{ label: <Trans i18nKey={`stages.${match.params.stage}`} /> }],
}

export default function PublicationStage() {
  const { stage = "" } = useParams()
  const { publication, kind } = useOutletContext<PublicationContext>()
  if (kind && !kind.stages.includes(stage)) {
    return <Navigate to={`/p/${publication.id}/${publication.current_stage}`} replace />
  }
  if (stage === "briefing") return <BriefingStage />
  return <ComingSoonStage stage={stage} />
}
