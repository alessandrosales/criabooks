import { useTranslation } from "react-i18next"

/**
 * Guide copy for one Kind: looks up `guide.<family>.kinds.<kind>.<key>` first and falls
 * back to the family's shared `guide.<family>.<key>`, so a manga never reads comic copy
 * and a workbook never reads "capítulo".
 */
export function useKindText(family: "comics" | "prose" | "puzzles", kind: string) {
  const { t } = useTranslation()
  return (key: string, options?: Record<string, unknown>): string =>
    t([`guide.${family}.kinds.${kind}.${key}`, `guide.${family}.${key}`], options ?? {})
}

/** Job labels as each Kind names them, for InlineJobStatus (`guide.<family>.jobs.*`). */
export function useKindJobLabels(
  family: "comics" | "prose" | "puzzles",
  kind: string,
  jobs: string[],
) {
  const kt = useKindText(family, kind)
  return Object.fromEntries(
    jobs.map((job) => [`${family}.${job}`, kt(`jobs.${job}`, { defaultValue: "" })]),
  )
}

export type KindText = ReturnType<typeof useKindText>
