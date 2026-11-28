import { ArrowLeft01Icon, LockIcon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useState } from "react"
import { useTranslation } from "react-i18next"

import { Arrow } from "~/components/ui/arrow"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { HubCard } from "~/features/hub/Hub"
import { cn } from "~/lib/utils"

/** One page of the story guide; each one unlocks the next. */
export type GuideStep<K extends string = string> = {
  key: K
  done: boolean
  unlocked: boolean
  title: string
  hint: string
  doneWhen: string
  /** Short state shown next to the title in the hub (e.g. "3 personagens"). */
  extra?: string
}

export function guideState<K extends string>(steps: GuideStep<K>[]) {
  const current = steps.find((s) => !s.done)?.key ?? null
  return { current, complete: current === null, done: steps.filter((s) => s.done).length }
}

/**
 * The story guide as a sequence of pages, shared by every Kind: the author edits one page
 * at a time and moves back and forth; the AI generation in the header fills what is missing.
 */
export function GuideWizard<K extends string>({
  steps,
  render,
  onExit,
  status,
}: {
  steps: GuideStep<K>[]
  render: (key: K) => ReactNode
  onExit?: () => void
  /** Inline job progress for the guide's jobs. */
  status?: ReactNode
}) {
  const { t } = useTranslation()
  const order = steps.map((s) => s.key)
  const { complete } = guideState(steps)
  const [step, setStep] = useState<K>(() => steps.find((s) => !s.done)?.key ?? order[0])
  const index = Math.max(0, order.indexOf(step))
  const current = steps[index]
  const prev = steps[index - 1]
  const next = steps[index + 1]

  const go = (target: K) => {
    setStep(target)
    window.scrollTo({ top: 0, behavior: "smooth" })
  }

  return (
    <div className="flex flex-col gap-6">
      <nav aria-label={t("guide.stepsLabel")}>
        <ol
          className={cn(
            "grid gap-2",
            steps.length === 4 && "sm:grid-cols-4",
            steps.length === 3 && "sm:grid-cols-3",
            steps.length === 2 && "sm:grid-cols-2",
          )}
        >
          {steps.map((s, i) => {
            const active = s.key === step
            return (
              <li key={s.key}>
                <button
                  type="button"
                  disabled={!s.unlocked}
                  aria-current={active ? "step" : undefined}
                  onClick={() => go(s.key)}
                  className={cn(
                    "flex w-full items-center gap-3 border p-3 text-left transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/40 disabled:cursor-not-allowed",
                    active
                      ? "border-deep bg-mint-soft/40"
                      : "bg-surface hover:border-ink/30 disabled:opacity-55 disabled:hover:border-border",
                  )}
                >
                  <StepDot index={i + 1} done={s.done} locked={!s.unlocked} />
                  <span className="flex min-w-0 flex-col">
                    <span className="truncate font-semibold text-sm">{s.title}</span>
                    <span className="text-muted-foreground text-xs">
                      {s.done
                        ? t("guide.done")
                        : s.unlocked
                          ? t("guide.pending")
                          : t("guide.locked")}
                    </span>
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      </nav>

      {status}

      <section className="flex flex-col gap-5">
        <header className="flex flex-col gap-1">
          <p className="text-muted-foreground text-xs uppercase tracking-widest">
            {t("guide.stepOf", { index: index + 1, total: steps.length })}
          </p>
          <h2 className="font-heading font-semibold text-2xl tracking-[-0.02em] text-ink">
            {current.title}
          </h2>
          <p className="max-w-2xl text-ink-soft text-sm">{current.hint}</p>
        </header>
        {render(current.key)}
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t pt-5">
        {prev ? (
          <Button type="button" variant="ghost" onClick={() => go(prev.key)}>
            <HugeiconsIcon icon={ArrowLeft01Icon} size={16} strokeWidth={2} aria-hidden />
            {t("guide.prev", { step: prev.title })}
          </Button>
        ) : onExit ? (
          <Button type="button" variant="ghost" onClick={onExit}>
            <HugeiconsIcon icon={ArrowLeft01Icon} size={16} strokeWidth={2} aria-hidden />
            {t("guide.backToHub")}
          </Button>
        ) : (
          <span />
        )}
        <div className="flex flex-wrap items-center gap-3">
          {!current.done && (
            <span className="text-muted-foreground text-xs">{current.doneWhen}</span>
          )}
          {next ? (
            <Button
              type="button"
              disabled={!current.done && !next.unlocked}
              onClick={() => go(next.key)}
            >
              {t("guide.next", { step: next.title })}
              <Arrow />
            </Button>
          ) : (
            onExit && (
              <Button type="button" disabled={!complete} onClick={onExit}>
                {t("guide.finish")}
                <Arrow />
              </Button>
            )
          )}
        </div>
      </footer>
    </div>
  )
}

function StepDot({ index, done, locked }: { index: number; done: boolean; locked: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex size-7 shrink-0 items-center justify-center rounded-full font-semibold text-xs tabular",
        done
          ? "bg-deep text-on-deep"
          : locked
            ? "bg-muted text-muted-foreground"
            : "border bg-surface text-ink",
      )}
    >
      {done ? (
        <HugeiconsIcon icon={Tick02Icon} size={14} strokeWidth={2.4} aria-hidden />
      ) : locked ? (
        <HugeiconsIcon icon={LockIcon} size={13} strokeWidth={2} aria-hidden />
      ) : (
        index
      )}
    </span>
  )
}

/** The guide's card on the stage hub: progress per page and the way in. */
export function GuideHubCard<K extends string>({
  steps,
  photo,
  title,
  onOpen,
}: {
  steps: GuideStep<K>[]
  photo: string
  title: string
  onOpen: () => void
}) {
  const { t } = useTranslation()
  const { current, complete, done } = guideState(steps)
  const currentTitle = steps.find((s) => s.key === current)?.title ?? ""
  return (
    <HubCard
      featured
      tone={complete ? "cream" : "mint"}
      photo={photo}
      title={title}
      status={<Badge variant="outline">{t("guide.progress", { done, total: steps.length })}</Badge>}
      actions={
        <Button type="button" size="sm" onClick={onOpen}>
          {complete
            ? t("guide.review")
            : done > 0
              ? t("guide.continue", { step: currentTitle })
              : t("guide.create")}
          <Arrow />
        </Button>
      }
    >
      <ol className="mt-1 flex flex-col gap-2">
        {steps.map((x, i) => (
          <li key={x.key} className="flex items-center gap-2.5">
            <span
              className={cn(
                "inline-flex size-5 shrink-0 items-center justify-center rounded-full font-semibold text-[11px]",
                x.done ? "bg-deep text-on-deep" : "border border-border bg-surface text-ink",
              )}
            >
              {x.done ? (
                <HugeiconsIcon icon={Tick02Icon} size={11} strokeWidth={2.6} aria-hidden />
              ) : (
                i + 1
              )}
            </span>
            <span className={cn(x.done && "text-ink")}>
              {x.title}
              {x.extra ? ` · ${x.extra}` : ""}
            </span>
          </li>
        ))}
      </ol>
    </HubCard>
  )
}
