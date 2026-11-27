import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { revisionUrl } from "~/lib/api/client"
import { cn } from "~/lib/utils"
import { type ColoringJob, useStartJob } from "./queries"

/** An immutable asset revision (served with long cache headers). */
export function RevisionImage({
  revisionId,
  alt,
  className,
  fallback,
}: {
  revisionId: string | null | undefined
  alt: string
  className?: string
  fallback?: ReactNode
}) {
  if (!revisionId) {
    return (
      <div
        className={cn(
          "flex items-center justify-center bg-muted text-muted-foreground text-xs",
          className,
        )}
      >
        {fallback}
      </div>
    )
  }
  return (
    <a href={revisionUrl(revisionId)} target="_blank" rel="noreferrer" className="block">
      <img
        src={revisionUrl(revisionId)}
        alt={alt}
        loading="lazy"
        className={cn("bg-white object-contain", className)}
      />
    </a>
  )
}

const STATUS_VARIANT: Record<string, "secondary" | "outline" | "destructive" | "default"> = {
  done: "default",
  ready: "default",
  generating: "secondary",
  error: "destructive",
}

export function StatusBadge({ status }: { status: string }) {
  const { t } = useTranslation()
  return (
    <Badge variant={STATUS_VARIANT[status] ?? "outline"}>
      {t(`coloring.status.${status}`, status)}
    </Badge>
  )
}

/** Enqueues a coloring job for this publication; progress shows in the Activity panel. */
export function JobButton({
  publicationId,
  job,
  payload,
  children,
  variant = "outline",
  size = "sm",
  disabled,
  onStarted,
}: {
  publicationId: string
  job: ColoringJob
  payload?: Record<string, unknown>
  children: ReactNode
  variant?: "default" | "outline" | "ghost" | "secondary"
  size?: "xs" | "sm" | "default"
  disabled?: boolean
  onStarted?: () => void
}) {
  const start = useStartJob(publicationId)
  return (
    <Button
      variant={variant}
      size={size}
      disabled={disabled || start.isPending}
      onClick={() => start.mutate({ job, payload }, { onSuccess: () => onStarted?.() })}
    >
      {children}
    </Button>
  )
}

export function FileButton({
  label,
  onFile,
  disabled,
  size = "sm",
}: {
  label: string
  onFile: (file: File) => void
  disabled?: boolean
  size?: "xs" | "sm" | "default"
}) {
  return (
    <label className={cn("inline-flex", disabled && "pointer-events-none opacity-50")}>
      <input
        type="file"
        accept="image/png,image/jpeg,image/webp"
        className="sr-only"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onFile(file)
          e.target.value = ""
        }}
      />
      <span className={cn(buttonVariants({ variant: "outline", size }), "cursor-pointer")}>
        {label}
      </span>
    </label>
  )
}
