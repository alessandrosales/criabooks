import type { ReactNode } from "react"
import { useTranslation } from "react-i18next"

import { Spinner } from "~/components/ui/spinner"
import { cn } from "~/lib/utils"

/** The "IA trabalhando" chip: spinner plus what is being produced. */
export function AiBusyChip({ label, className }: { label?: string; className?: string }) {
  const { t } = useTranslation()
  return (
    <span
      role="status"
      aria-live="polite"
      className={cn(
        "inline-flex max-w-full items-center gap-2 rounded-full border border-mint-deep bg-mint-soft px-3 py-1.5 font-medium text-deep text-xs shadow-sm",
        className,
      )}
    >
      <Spinner className="size-3.5 shrink-0" aria-hidden />
      <span className="truncate">{label || t("ai.generating")}</span>
    </span>
  )
}

/**
 * Covers an image slot while the AI draws it: a soft shimmer over the current art (or the
 * empty slot) and the worker's message in the middle.
 */
export function AiBusyImage({
  label,
  className,
  children,
}: {
  label?: string
  className?: string
  children?: ReactNode
}) {
  return (
    <div className={cn("relative overflow-hidden bg-muted", className)} aria-busy="true">
      {children && <div className="absolute inset-0 opacity-35 blur-[1px]">{children}</div>}
      <div className="ai-shimmer absolute inset-0" aria-hidden />
      <div className="absolute inset-0 flex items-center justify-center p-3">
        <AiBusyChip label={label} />
      </div>
    </div>
  )
}

/**
 * Wraps a block the AI is rewriting (concept, cast, outline, a chapter): the content dims
 * and is not editable, and a sticky chip says what is being written.
 */
export function AiBusyRegion({
  busy,
  label,
  className,
  children,
}: {
  busy: boolean
  label?: string
  className?: string
  children: ReactNode
}) {
  return (
    <div className={cn("relative", className)} aria-busy={busy || undefined}>
      {busy && (
        <div className="pointer-events-none sticky top-3 z-10 flex h-0 justify-center">
          <AiBusyChip label={label} className="-translate-y-1/2" />
        </div>
      )}
      <div
        className={cn(
          "transition-opacity",
          busy && "pointer-events-none select-none opacity-45 [&_*]:animate-none",
        )}
        inert={busy || undefined}
      >
        {children}
      </div>
      {busy && <div className="ai-shimmer pointer-events-none absolute inset-0" aria-hidden />}
    </div>
  )
}
