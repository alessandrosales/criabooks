import { Trans } from "react-i18next"
import { Navigate, useOutletContext, useParams } from "react-router"

import { ColoringStage, isColoringStage } from "~/features/coloring/ColoringStage"
import { ComicStage, isComicStage } from "~/features/comics/ComicStage"
import { isProseStage, ProseStage } from "~/features/prose/ProseStage"
import type { PublicationContext } from "~/features/publication/PublicationLayout"
import { KIND_STEP } from "~/features/publication/PublicationLayout"
import { BriefingStage } from "~/features/publication/stages/BriefingStage"
import { ComingSoonStage } from "~/features/publication/stages/ComingSoonStage"
import { KindStage } from "~/features/publication/stages/KindStage"
import { isPuzzleStage, PuzzleStage } from "~/features/puzzles/PuzzleStage"
import type { RouteHandle } from "~/features/shell/crumbs"

export const handle: RouteHandle = {
  crumbs: (match) => [{ label: <Trans i18nKey={`stages.${match.params.stage}`} /> }],
}

const PUZZLE_KINDS = new Set([
  "word_search",
  "crossword",
  "maze",
  "dot_to_dot",
  "sudoku",
  "cryptogram",
  "activity_book",
  "planner",
  "papercraft",
])

const COMIC_KINDS = new Set(["manga", "webtoon", "comic", "picture_book"])

const PROSE_KINDS = new Set(["prose_book", "workbook", "gamebook", "tutorial", "magazine"])

const MOVED_STAGES: Record<string, string> = {
  outline: "identity",
  cover: "pages",
  review: "pages",
}

export default function PublicationStage() {
  const { stage = "" } = useParams()
  const { publication, kind } = useOutletContext<PublicationContext>()
  if (stage === KIND_STEP) return <KindStage />
  if (kind && !kind.stages.includes(stage)) {
    // Old stage links: the outline lives in the story guide; cover and review in pages.
    const moved = MOVED_STAGES[stage]
    const fallback =
      moved && kind.stages.includes(moved)
        ? moved
        : kind.stages.includes(publication.current_stage)
          ? publication.current_stage
          : (kind.stages[0] ?? "briefing")
    return <Navigate to={`/p/${publication.id}/${fallback}`} replace />
  }
  if (stage === "briefing") return <BriefingStage />
  if (publication.kind === "coloring_book" && isColoringStage(stage)) {
    return <ColoringStage publicationId={publication.id} stage={stage} />
  }
  if (PUZZLE_KINDS.has(publication.kind) && isPuzzleStage(stage)) {
    return <PuzzleStage publicationId={publication.id} stage={stage} />
  }
  if (COMIC_KINDS.has(publication.kind) && isComicStage(stage)) {
    return <ComicStage publicationId={publication.id} stage={stage} />
  }
  if (PROSE_KINDS.has(publication.kind) && isProseStage(stage)) {
    return <ProseStage publicationId={publication.id} stage={stage} />
  }
  return <ComingSoonStage stage={stage} />
}
