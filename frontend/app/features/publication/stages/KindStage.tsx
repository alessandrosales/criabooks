import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useNavigate, useOutletContext } from "react-router"
import { toast } from "sonner"

import { Alert, AlertDescription, AlertTitle } from "~/components/ui/alert"
import { Arrow } from "~/components/ui/arrow"
import { Button } from "~/components/ui/button"
import { StepFooterNav } from "~/features/hub/Hub"
import { useKinds } from "~/features/kinds/queries"
import { KindPicker } from "~/features/library/KindPicker"
import { QueryState } from "~/features/shell/QueryState"
import type { PublicationContext } from "../PublicationLayout"
import { useChangeKind } from "../queries"

/** Step 0: the book type chosen at creation; it can be switched while the book is empty. */
export function KindStage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { publication, kind, stages } = useOutletContext<PublicationContext>()
  const kinds = useKinds()
  const change = useChangeKind(publication.id)
  const [chosen, setChosen] = useState(publication.kind)
  const locked = publication.kind_locked_reason ?? null
  const dirty = chosen !== publication.kind
  const chosenLabel = kinds.data?.find((k) => k.key === chosen)?.label ?? chosen
  const firstStage = stages[0] ?? "briefing"

  const apply = () =>
    change.mutate(chosen, {
      onSuccess: (tree) => {
        toast.success(t("kindStage.changed", { kind: chosenLabel }))
        void navigate(`/p/${tree.id}/${tree.current_stage}`)
      },
      onError: (error) => toast.error(error.message),
    })

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-1.5">
        <h1 className="font-heading text-2xl leading-[1.1] font-semibold tracking-[-0.025em] text-ink sm:text-3xl">
          {t("kindStage.title")}
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-ink-soft sm:text-base">
          {t("kindStage.lede", { kind: kind?.label ?? publication.kind })}
        </p>
      </header>

      {locked && (
        <Alert>
          <AlertTitle>{t("kindStage.lockedTitle")}</AlertTitle>
          <AlertDescription>{t("kindStage.lockedBody", { reason: locked })}</AlertDescription>
        </Alert>
      )}

      <QueryState
        isPending={kinds.isPending}
        error={kinds.error}
        onRetry={() => void kinds.refetch()}
      >
        <KindPicker
          kinds={kinds.data ?? []}
          value={chosen}
          onChange={setChosen}
          current={publication.kind}
          disabled={Boolean(locked) || change.isPending}
        />
      </QueryState>

      {dirty && !locked && (
        <div className="flex flex-wrap items-center justify-between gap-3 border bg-surface p-4">
          <p className="max-w-prose text-sm text-ink-soft">
            {t("kindStage.warning", { kind: chosenLabel })}
          </p>
          <div className="flex gap-2">
            <Button variant="ghost" onClick={() => setChosen(publication.kind)}>
              {t("common.cancel")}
            </Button>
            <Button onClick={apply} disabled={change.isPending}>
              {t("kindStage.apply", { kind: chosenLabel })}
              <Arrow />
            </Button>
          </div>
        </div>
      )}

      <StepFooterNav
        next={{
          to: `/p/${publication.id}/${firstStage}`,
          label: t("briefing.hub.nextAction", { stage: t(`stages.${firstStage}`) }),
          disabled: dirty,
        }}
      />
    </div>
  )
}
