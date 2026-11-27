import { cn } from "cn"
import type * as React from "react"

type CardTone = "surface" | "cream" | "mint" | "deep"

// Tokens re-scoped per tone so every shadcn part inside a card keeps its contrast.
const TONE: Record<CardTone, string> = {
  surface: "bg-surface text-ink ring-1 ring-border",
  cream:
    "bg-cream text-ink [--muted-foreground:var(--ink-soft)] [--muted:var(--cream-deep)] [--border:rgba(24,26,36,0.14)] [--accent:var(--cream-deep)]",
  mint: "bg-mint text-ink [--muted-foreground:var(--ink-soft)] [--muted:var(--mint-deep)] [--border:rgba(19,78,74,0.2)] [--accent:var(--mint-deep)] [--secondary:var(--surface)]",
  deep: "bg-deep text-on-deep [--foreground:var(--on-deep)] [--muted-foreground:var(--on-deep-soft)] [--muted:var(--deep-raised)] [--border:var(--deep-line)] [--input:var(--deep-line)] [--accent:var(--deep-raised)] [--accent-foreground:var(--on-deep)] [--ring:var(--mint)] [--primary:var(--mint)] [--primary-foreground:var(--deep)] [--secondary:var(--deep-raised)] [--secondary-foreground:var(--on-deep)]",
}

function Card({
  className,
  size = "default",
  tone = "surface",
  notch = tone !== "surface",
  ...props
}: React.ComponentProps<"div"> & { size?: "default" | "sm"; tone?: CardTone; notch?: boolean }) {
  return (
    <div
      data-slot="card"
      data-size={size}
      data-tone={tone}
      className={cn(
        "group/card flex flex-col gap-(--card-spacing) overflow-hidden rounded-[calc(var(--radius)*0.5)] py-(--card-spacing) text-sm [--card-spacing:--spacing(7)] has-[>img:first-child]:pt-0 data-[size=sm]:[--card-spacing:--spacing(5)]",
        TONE[tone],
        notch && "notch",
        className,
      )}
      {...props}
    />
  )
}

function CardHeader({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-header"
      className={cn(
        "group/card-header @container/card-header grid auto-rows-min items-start gap-1.5 rounded-none px-(--card-spacing) has-data-[slot=card-action]:grid-cols-[1fr_auto] has-data-[slot=card-description]:grid-rows-[auto_auto] [.border-b]:pb-(--card-spacing)",
        className,
      )}
      {...props}
    />
  )
}

function CardTitle({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-title"
      className={cn(
        "font-heading text-lg leading-snug font-semibold tracking-[-0.015em]",
        className,
      )}
      {...props}
    />
  )
}

function CardDescription({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-description"
      className={cn("text-sm leading-relaxed text-muted-foreground", className)}
      {...props}
    />
  )
}

function CardAction({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-action"
      className={cn("col-start-2 row-span-2 row-start-1 self-start justify-self-end", className)}
      {...props}
    />
  )
}

function CardContent({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div data-slot="card-content" className={cn("px-(--card-spacing)", className)} {...props} />
  )
}

function CardFooter({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      data-slot="card-footer"
      className={cn(
        "flex items-center px-(--card-spacing) [.border-t]:pt-(--card-spacing)",
        className,
      )}
      {...props}
    />
  )
}

export { Card, CardAction, CardContent, CardDescription, CardFooter, CardHeader, CardTitle }
