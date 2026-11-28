import { Tick02Icon } from "@hugeicons/core-free-icons"
import { HugeiconsIcon } from "@hugeicons/react"
import { useTranslation } from "react-i18next"

import { ZoomButton } from "~/components/image-lightbox"
import { Button } from "~/components/ui/button"
import { FileButton, RevisionImage } from "~/features/coloring/components"
import { cn } from "~/lib/utils"

export type AnchorPresetItem = {
  key: string
  label: string
  selected: boolean
}

/**
 * Shared style-reference picker for the Visual Anchor stage across all illustrated formats:
 * author uploads + selectable Kind/category sample pages with zoom.
 */
export function AnchorReferencesSection({
  presets,
  uploads,
  presetUrl,
  pending,
  onSet,
  onAdd,
}: {
  presets: AnchorPresetItem[]
  uploads: string[]
  presetUrl: (key: string) => string
  pending?: boolean
  onSet: (nextPresets: string[], nextUploads: string[]) => void
  onAdd: (files: File[]) => void
}) {
  const { t } = useTranslation()
  const selected = presets.filter((p) => p.selected).map((p) => p.key)
  const total = selected.length + uploads.length
  const togglePreset = (key: string) =>
    onSet(selected.includes(key) ? selected.filter((k) => k !== key) : [...selected, key], uploads)

  return (
    <section className="flex flex-col gap-4 border-t pt-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="flex max-w-prose flex-col gap-1">
          <h3 className="font-heading font-semibold text-base">{t("coloring.anchor.refsTitle")}</h3>
          <p className="text-muted-foreground text-xs">
            {t("coloring.anchor.refsHint", { count: total, max: 6 })}
          </p>
        </div>
        <FileButton label={t("coloring.anchor.refsAdd")} disabled={pending} onFiles={onAdd} />
      </div>

      {uploads.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-xs uppercase tracking-widest">
            {t("coloring.anchor.refsMine")}
          </p>
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {uploads.map((rid) => (
              <li key={rid} className="flex flex-col gap-1.5">
                <RevisionImage
                  revisionId={rid}
                  alt={t("coloring.anchor.refsMine")}
                  className="aspect-[3/4] w-full border-2 border-deep"
                />
                <Button
                  type="button"
                  size="xs"
                  variant="ghost"
                  disabled={pending}
                  onClick={() =>
                    onSet(
                      selected,
                      uploads.filter((u) => u !== rid),
                    )
                  }
                >
                  {t("common.delete")}
                </Button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {presets.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="font-semibold text-xs uppercase tracking-widest">
            {t("coloring.anchor.refsCategory")}
          </p>
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4 lg:grid-cols-6">
            {presets.map((preset) => (
              <li key={preset.key} className="relative">
                <ZoomButton
                  src={presetUrl(preset.key)}
                  alt={preset.label}
                  className="absolute bottom-8 left-1.5 z-10"
                />
                <button
                  type="button"
                  aria-pressed={preset.selected}
                  disabled={pending}
                  onClick={() => togglePreset(preset.key)}
                  className={cn(
                    "group relative flex w-full flex-col gap-1.5 text-left outline-none focus-visible:ring-2 focus-visible:ring-ring/40",
                    !preset.selected && "opacity-60 hover:opacity-100",
                  )}
                >
                  <img
                    src={presetUrl(preset.key)}
                    alt={preset.label}
                    loading="lazy"
                    className={cn(
                      "aspect-[3/4] w-full border-2 bg-white object-contain transition-colors",
                      preset.selected ? "border-deep" : "border-transparent",
                    )}
                  />
                  {preset.selected && (
                    <span className="absolute top-1.5 right-1.5 inline-flex size-5 items-center justify-center rounded-full bg-deep text-on-deep">
                      <HugeiconsIcon icon={Tick02Icon} size={12} strokeWidth={2.6} aria-hidden />
                    </span>
                  )}
                  <span className="truncate text-xs">{preset.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
