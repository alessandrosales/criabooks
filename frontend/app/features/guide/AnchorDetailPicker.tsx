import { useTranslation } from "react-i18next"

import { Button } from "~/components/ui/button"

export type AnchorDetailLevel = "low" | "medium" | "high"

const LEVELS: readonly AnchorDetailLevel[] = ["low", "medium", "high"]

/** Selector for the visual anchor's detail density when generating with AI. */
export function AnchorDetailPicker({
  value,
  onChange,
  disabled,
}: {
  value: AnchorDetailLevel
  onChange: (next: AnchorDetailLevel) => void
  disabled?: boolean
}) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium text-ink text-xs">{t("coloring.anchor.detailLabel")}</span>
        <div
          role="radiogroup"
          aria-label={t("coloring.anchor.detailLabel")}
          className="inline-flex items-center gap-1 rounded-full border bg-surface p-0.5"
        >
          {LEVELS.map((level) => {
            const active = value === level
            return (
              <Button
                key={level}
                type="button"
                role="radio"
                aria-checked={active}
                size="xs"
                variant={active ? "default" : "ghost"}
                disabled={disabled}
                onClick={() => onChange(level)}
                className="rounded-full px-3"
              >
                {t(`coloring.anchor.detail.${level}.label`)}
              </Button>
            )
          })}
        </div>
      </div>
      <p className="text-muted-foreground text-xs">{t(`coloring.anchor.detail.${value}.hint`)}</p>
    </div>
  )
}
