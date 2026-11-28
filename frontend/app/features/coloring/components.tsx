import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"

import { AiBusyImage } from "~/components/ai-busy"
import { ZoomableImage } from "~/components/image-lightbox"
import { Badge } from "~/components/ui/badge"
import { Button, buttonVariants } from "~/components/ui/button"
import { Spinner } from "~/components/ui/spinner"
import { revisionUrl } from "~/lib/api/client"
import { cn } from "~/lib/utils"
import { type ColoringJob, useStartJob } from "./queries"

/** An immutable asset revision (served with long cache headers). */
export function RevisionImage({
  revisionId,
  alt,
  className,
  fallback,
  busy,
  busyLabel,
}: {
  revisionId: string | null | undefined
  alt: string
  className?: string
  fallback?: ReactNode
  /** The AI is producing this image: shows a shimmer and the worker's message on top. */
  busy?: boolean
  busyLabel?: string
}) {
  if (busy) {
    return (
      <AiBusyImage label={busyLabel} className={className}>
        {revisionId ? (
          <img src={revisionUrl(revisionId)} alt="" className="size-full bg-white object-contain" />
        ) : null}
      </AiBusyImage>
    )
  }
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
    <ZoomableImage
      src={revisionUrl(revisionId)}
      alt={alt}
      className={cn("bg-white object-contain", className)}
    />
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
  busy,
  onStarted,
}: {
  publicationId: string
  job: ColoringJob
  payload?: Record<string, unknown>
  children: ReactNode
  variant?: "default" | "outline" | "ghost" | "secondary"
  size?: "xs" | "sm" | "default"
  disabled?: boolean
  /** The AI is already producing what this button asks for. */
  busy?: boolean
  onStarted?: () => void
}) {
  const start = useStartJob(publicationId)
  const working = busy || start.isPending
  return (
    <Button
      variant={variant}
      size={size}
      disabled={disabled || working}
      aria-busy={working || undefined}
      onClick={() => start.mutate({ job, payload }, { onSuccess: () => onStarted?.() })}
    >
      {working && <Spinner className="size-3.5" aria-hidden />}
      {children}
    </Button>
  )
}

export function FileButton({
  label,
  onFile,
  onFiles,
  disabled,
  size = "sm",
}: {
  label: string
  onFile?: (file: File) => void
  /** When given, the picker accepts several images at once. */
  onFiles?: (files: File[]) => void
  disabled?: boolean
  size?: "xs" | "sm" | "default"
}) {
  return (
    <label className={cn("inline-flex", disabled && "pointer-events-none opacity-50")}>
      <input
        type="file"
        accept="image/png,image/jpeg,image/webp"
        className="sr-only"
        multiple={Boolean(onFiles)}
        onChange={(e) => {
          const files = Array.from(e.target.files ?? [])
          if (onFiles && files.length) onFiles(files)
          else if (files[0]) onFile?.(files[0])
          e.target.value = ""
        }}
      />
      <span className={cn(buttonVariants({ variant: "outline", size }), "cursor-pointer")}>
        {label}
      </span>
    </label>
  )
}
