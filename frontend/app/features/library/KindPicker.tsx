import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Card, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import { RadioGroup, RadioGroupItem } from "~/components/ui/radio-group"
import { PHOTOS } from "~/features/hub/Hub"
import type { Kind } from "~/lib/api/types"

export const KIND_PHOTO: Record<string, string> = {
  coloring_book: PHOTOS.shavings,
  word_search: PHOTOS.letterpress,
  crossword: PHOTOS.typecase,
  maze: PHOTOS.sketchbook,
  dot_to_dot: PHOTOS.shavings,
  sudoku: PHOTOS.typecase,
  cryptogram: PHOTOS.letterpress,
  activity_book: PHOTOS.printStudio,
  manga: PHOTOS.sketchbook,
  webtoon: PHOTOS.shavings,
  comic: PHOTOS.printStudio,
  prose_book: PHOTOS.paper,
}

/** The book types as selectable photo cards (new book and "Tipo de livro" step). */
export function KindPicker({
  kinds,
  value,
  onChange,
  current,
  disabled = false,
}: {
  kinds: Kind[]
  value: string
  onChange: (kind: string) => void
  /** The publication's saved type, flagged on its card. */
  current?: string
  disabled?: boolean
}) {
  const { t } = useTranslation()
  return (
    <RadioGroup
      value={value}
      onValueChange={(v) => onChange(String(v))}
      aria-label={t("create.kind")}
      disabled={disabled}
      className="grid gap-4 md:grid-cols-2 xl:grid-cols-3"
    >
      {kinds.map((k) => {
        const selected = value === k.key
        return (
          <label
            key={k.key}
            htmlFor={`kind-${k.key}`}
            data-hub-card
            className={
              disabled ? "block cursor-not-allowed opacity-60" : "group/card block cursor-pointer"
            }
          >
            <Card
              tone={selected ? "mint" : "cream"}
              className="h-full gap-5 py-0 transition-transform duration-300 group-hover/card:-translate-y-0.5"
            >
              <div className="aspect-[16/10] overflow-hidden">
                <img
                  src={KIND_PHOTO[k.key] ?? PHOTOS.paper}
                  alt=""
                  loading="lazy"
                  className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
                />
              </div>
              <CardHeader className="pb-(--card-spacing)">
                <div className="flex items-start justify-between gap-3">
                  <CardTitle className="text-xl">{k.label}</CardTitle>
                  <RadioGroupItem id={`kind-${k.key}`} value={k.key} className="mt-1" />
                </div>
                <CardDescription>{k.description}</CardDescription>
                {current === k.key && (
                  <div>
                    <Badge variant="outline">{t("kindStage.current")}</Badge>
                  </div>
                )}
              </CardHeader>
            </Card>
          </label>
        )
      })}
    </RadioGroup>
  )
}
