import { useTranslation } from "react-i18next"

import { Badge } from "~/components/ui/badge"
import { Card, CardDescription, CardHeader, CardTitle } from "~/components/ui/card"
import { RadioGroup, RadioGroupItem } from "~/components/ui/radio-group"
import { PHOTOS } from "~/features/hub/Hub"
import type { Kind } from "~/lib/api/types"

export const KIND_PHOTO: Record<string, string> = {
  coloring_book: PHOTOS.shavings,
  word_search: "/images/kinds/word_search.jpg",
  crossword: PHOTOS.typecase,
  maze: "/images/kinds/maze.jpg",
  dot_to_dot: "/images/kinds/dot_to_dot.jpg",
  sudoku: "/images/kinds/sudoku.jpg",
  cryptogram: "/images/kinds/cryptogram.jpg",
  activity_book: "/images/kinds/activity_book.jpg",
  manga: "/images/kinds/manga.jpg",
  webtoon: "/images/kinds/webtoon.jpg",
  comic: "/images/kinds/comic.jpg",
  prose_book: "/images/kinds/prose_book.jpg",
  picture_book: "/images/kinds/picture_book.jpg",
  workbook: "/images/kinds/workbook.jpg",
  gamebook: "/images/kinds/gamebook.jpg",
  tutorial: "/images/kinds/tutorial.jpg",
  magazine: "/images/kinds/magazine.jpg",
  planner: "/images/kinds/planner.jpg",
  papercraft: "/images/kinds/papercraft.jpg",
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
      className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4"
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
              className="h-full gap-3 py-0 transition-transform duration-300 group-hover/card:-translate-y-0.5"
            >
              <div className="aspect-[16/9] overflow-hidden">
                <img
                  src={KIND_PHOTO[k.key] ?? PHOTOS.paper}
                  alt=""
                  loading="lazy"
                  className="h-full w-full object-cover transition-transform duration-500 group-hover/card:scale-[1.03]"
                />
              </div>
              <CardHeader className="gap-1 px-4 pb-4">
                <div className="flex items-start justify-between gap-3">
                  <CardTitle className="text-base">{k.label}</CardTitle>
                  <RadioGroupItem id={`kind-${k.key}`} value={k.key} className="mt-0.5" />
                </div>
                <CardDescription className="line-clamp-2 text-xs">{k.description}</CardDescription>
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
