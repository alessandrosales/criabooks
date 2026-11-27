import { ArrowLeft01Icon, ArrowRight01Icon, Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { type ReactNode, useRef } from "react"
import { useTranslation } from "react-i18next"
import { Link } from "react-router"

import { Button, buttonVariants } from "~/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "~/components/ui/card"
import { cn } from "~/lib/utils"
import { useHubEntrance } from "./motion"

/** A stage's decision hub: clear page heading, short context, then the cards to act on. */
export function Hub({
  title,
  lede,
  motionKey,
  children,
}: {
  title: string | string[]
  lede?: ReactNode
  next?: string
  motionKey: string
  children: ReactNode
}) {
  const ref = useRef<HTMLElement>(null)
  const lines = Array.isArray(title) ? title : [title]
  useHubEntrance(ref, motionKey)
  return (
    <section ref={ref} className="flex flex-col gap-6">
      <header className="flex flex-col gap-1.5">
        <h1 className="font-heading text-2xl leading-[1.1] font-semibold tracking-[-0.025em] text-ink sm:text-3xl">
          {lines.map((line) => (
            <span key={line} className="block overflow-hidden pb-[0.04em]">
              <span data-hub-line className="block">
                {line}
              </span>
            </span>
          ))}
        </h1>
        {lede && (
          <p data-hub-lede className="max-w-2xl text-sm leading-relaxed text-ink-soft sm:text-base">
            {lede}
          </p>
        )}
      </header>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{children}</div>
    </section>
  )
}

type Tone = "surface" | "cream" | "mint" | "deep"

/**
 * One decision. `featured` spans two columns with a photograph on the left, like the
 * reference's lime plan card; the rest are compact cards with their status and action.
 */
export function HubCard({
  tone = "cream",
  featured = false,
  photo,
  media,
  step,
  done = false,
  status,
  title,
  children,
  actions,
  className,
}: {
  tone?: Tone
  featured?: boolean
  photo?: string
  media?: ReactNode
  step?: number
  done?: boolean
  status?: ReactNode
  title: string
  children?: ReactNode
  actions?: ReactNode
  className?: string
}) {
  const picture =
    media ??
    (photo ? (
      <img
        src={photo}
        alt=""
        loading={featured ? "eager" : "lazy"}
        className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
      />
    ) : null)
  if (featured) {
    return (
      <Card
        data-hub-card
        tone={tone}
        className={cn(
          "grid h-full gap-0 py-0 md:col-span-2 md:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]",
          className,
        )}
      >
        {picture && (
          <div className="relative min-h-52 overflow-hidden md:min-h-60 [&>img]:absolute [&>img]:inset-0">
            {picture}
          </div>
        )}
        <div className="flex flex-col justify-center gap-3 p-6 md:p-8">
          {status}
          <h2 className="font-heading text-2xl leading-tight font-semibold tracking-[-0.02em] sm:text-[1.65rem]">
            {title}
          </h2>
          {children && (
            <div className="text-muted-foreground max-w-prose text-sm leading-relaxed">
              {children}
            </div>
          )}
          {actions && <div className="flex flex-wrap gap-2 pt-2">{actions}</div>}
        </div>
      </Card>
    )
  }
  return (
    <Card
      data-hub-card
      tone={tone}
      size="sm"
      className={cn("h-full transition-shadow duration-300 hover:shadow-sm", className)}
    >
      {picture && (
        <div className="-mt-(--card-spacing) mb-1 aspect-[16/9] overflow-hidden">{picture}</div>
      )}
      <CardHeader className="gap-2">
        {(step !== undefined || status) && (
          <div className="mb-1 flex items-center justify-between gap-2">
            {step !== undefined ? (
              <span
                className={cn(
                  "inline-flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold tabular",
                  tone === "deep"
                    ? "bg-on-deep/15 text-on-deep"
                    : done
                      ? "bg-deep text-on-deep"
                      : tone === "mint"
                        ? "bg-deep text-on-deep"
                        : "border border-border bg-surface text-ink",
                )}
              >
                {done ? (
                  <HugeiconsIcon icon={Tick02Icon} size={13} strokeWidth={2.4} aria-hidden />
                ) : (
                  step
                )}
              </span>
            ) : (
              <span />
            )}
            {status && <div>{status}</div>}
          </div>
        )}
        <CardTitle>{title}</CardTitle>
        {children && <CardDescription>{children}</CardDescription>}
      </CardHeader>
      {actions && <CardFooter className="mt-auto flex flex-wrap gap-2">{actions}</CardFooter>}
    </Card>
  )
}

export function HubDetail({
  id,
  title,
  children,
}: {
  id?: string
  title: string
  children: ReactNode
}) {
  return (
    <section id={id} className="flex scroll-mt-24 flex-col gap-4">
      <h2 className="font-heading text-xl font-semibold tracking-[-0.02em] sm:text-2xl">{title}</h2>
      <div>{children}</div>
    </section>
  )
}

/** Focused step header bar that returns the author to the stage's action hub. */
export function StepBackBar({
  title,
  subtitle,
  onBack,
  actions,
}: {
  title: string
  subtitle?: string
  onBack: () => void
  actions?: ReactNode
}) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-4 border-b pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div className="flex flex-col gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={onBack} className="-ml-2 w-fit">
          <HugeiconsIcon icon={ArrowLeft01Icon} size={15} strokeWidth={2} aria-hidden />
          {t("workspace.backToHub")}
        </Button>
        <h1 className="font-heading text-2xl leading-tight font-semibold tracking-[-0.02em] text-ink sm:text-3xl">
          {title}
        </h1>
        {subtitle && <p className="max-w-2xl text-sm leading-relaxed text-ink-soft">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

/** Step-by-step footer bar connecting previous and next publication stages. */
export function StepFooterNav({
  prev,
  next,
}: {
  prev?: { to: string; label: string }
  next?: { to: string; label: string; disabled?: boolean }
}) {
  const { t } = useTranslation()
  if (!prev && !next) return null
  return (
    <nav
      aria-label={t("stages.nav")}
      className="flex flex-wrap items-center justify-between gap-3 border-t pt-6"
    >
      {prev ? (
        <Link to={prev.to} className={buttonVariants({ variant: "outline", size: "sm" })}>
          <HugeiconsIcon icon={ArrowLeft01Icon} size={15} strokeWidth={2} aria-hidden />
          {prev.label}
        </Link>
      ) : (
        <span />
      )}
      {next &&
        (next.disabled ? (
          <Button type="button" size="sm" disabled>
            {next.label}
            <HugeiconsIcon icon={ArrowRight01Icon} size={15} strokeWidth={2} aria-hidden />
          </Button>
        ) : (
          <Link to={next.to} className={buttonVariants({ size: "sm" })}>
            {next.label}
            <HugeiconsIcon icon={ArrowRight01Icon} size={15} strokeWidth={2} aria-hidden />
          </Link>
        ))}
    </nav>
  )
}

export { CardContent }

export const PHOTOS = {
  paper: "/images/briefing-desk.jpg",
  pencil: "/images/briefing-desk.jpg",
  shavings: "/images/coloring-book.jpg",
  sketchbook: "/images/identity-sketchbook.jpg",
  letterpress: "/images/word-search.jpg",
  typecase: "/images/crossword.jpg",
  printStudio: "/images/print-studio.jpg",
} as const
