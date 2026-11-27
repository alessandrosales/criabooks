import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useOutletContext } from "react-router"

import { Hub, StepBackBar, StepFooterNav } from "~/features/hub/Hub"
import { InlineJobStatus } from "~/features/jobs/InlineJobStatus"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { QueryState } from "~/features/shell/QueryState"
import { AutopilotPipelineBanner } from "./AutopilotPipelineBanner"
import { type ColoringStageKey, type ColoringWorkTarget, HubCards, useHubCopy } from "./hubs"
import { useColoringBook } from "./queries"
import { ExportStage } from "./stages/ExportStage"
import { IdentityStage } from "./stages/IdentityStage"
import { OutlineStage } from "./stages/OutlineStage"
import { PagesStage } from "./stages/PagesStage"

const STAGES = {
  identity: IdentityStage,
  pages: PagesStage,
  export: ExportStage,
} as const

export function isColoringStage(stage: string): stage is ColoringStageKey {
  return stage in STAGES
}

/** Coloring book stage: opens on the action hub, then enters the focused stage workspace. */
export function ColoringStage({
  publicationId,
  stage,
}: {
  publicationId: string
  stage: ColoringStageKey
}) {
  const { t } = useTranslation()
  const { stages, stageIndex } = useOutletContext<PublicationContext>()
  const book = useColoringBook(publicationId)
  const copy = useHubCopy(stage)
  const Stage = STAGES[stage]
  const [workTarget, setWorkTarget] = useState<ColoringWorkTarget | null>(null)
  const [lastStage, setLastStage] = useState<ColoringStageKey>(stage)

  if (stage !== lastStage) {
    setLastStage(stage)
    setWorkTarget(null)
  }

  const prevStage = stages[stageIndex - 1]
  const nextStage = stages[stageIndex + 1]

  const workMeta =
    workTarget === "anchor"
      ? { title: t("coloring.anchor.title"), subtitle: t("coloring.anchor.hint") }
      : workTarget === "bible"
        ? { title: t("coloring.bible.title"), subtitle: t("coloring.bible.hint") }
        : workTarget === "cast"
          ? { title: t("coloring.cast.title"), subtitle: t("coloring.cast.hint") }
          : workTarget === "outline"
            ? { title: t("coloring.outline.title"), subtitle: t("coloring.outline.hint") }
            : { title: copy.title, subtitle: copy.lede }

  const footerNav = (
    <StepFooterNav
      prev={
        prevStage
          ? {
              to: `/p/${publicationId}/${prevStage}`,
              label: t(`stages.${prevStage}`),
            }
          : undefined
      }
      next={
        nextStage
          ? {
              to: `/p/${publicationId}/${nextStage}`,
              label: t("briefing.hub.nextAction", { stage: t(`stages.${nextStage}`) }),
            }
          : undefined
      }
    />
  )

  return (
    <QueryState isPending={book.isPending} error={book.error} onRetry={() => void book.refetch()}>
      {book.data &&
        (stage === "pages" || stage === "export" ? (
          <div className="flex flex-col gap-6">
            <AutopilotPipelineBanner book={book.data} />
            <header className="flex flex-col gap-1.5">
              <h1 className="font-heading text-2xl leading-[1.1] font-semibold tracking-[-0.025em] text-ink sm:text-3xl">
                {copy.title}
              </h1>
              <p className="max-w-2xl text-sm leading-relaxed text-ink-soft sm:text-base">
                {copy.lede}
              </p>
            </header>
            {stage === "pages" ? <PagesStage book={book.data} /> : <ExportStage book={book.data} />}
            {footerNav}
          </div>
        ) : workTarget !== null ? (
          <div className="flex flex-col gap-6">
            <AutopilotPipelineBanner book={book.data} />
            <StepBackBar
              title={workMeta.title}
              subtitle={workMeta.subtitle}
              onBack={() => setWorkTarget(null)}
            />
            {stage === "identity" && workTarget === "outline" ? (
              <OutlineStage book={book.data} />
            ) : stage === "identity" ? (
              <IdentityStage
                book={book.data}
                section={
                  workTarget === "anchor" || workTarget === "bible" || workTarget === "cast"
                    ? workTarget
                    : "all"
                }
              />
            ) : (
              <Stage book={book.data} />
            )}
          </div>
        ) : (
          <div className="flex flex-col gap-8">
            <AutopilotPipelineBanner book={book.data} />
            <InlineJobStatus publicationId={book.data.id} excludeTypes={["coloring.autopilot"]} />
            <Hub
              title={copy.title}
              lede={copy.lede}
              next={t("coloring.hub.nextMove")}
              motionKey={stage}
            >
              <HubCards
                stage={stage}
                book={book.data}
                onOpenWork={(target = "default") => setWorkTarget(target)}
              />
            </Hub>
            {footerNav}
          </div>
        ))}
    </QueryState>
  )
}
