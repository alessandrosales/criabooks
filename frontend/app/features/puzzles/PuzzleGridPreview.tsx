import { useState } from "react"
import { useTranslation } from "react-i18next"

import { ZoomableImage } from "~/components/image-lightbox"
import { Badge } from "~/components/ui/badge"
import { Button } from "~/components/ui/button"
import { revisionUrl } from "~/lib/api/client"
import type { PuzzlePage } from "~/lib/api/types"
import { cn } from "~/lib/utils"

interface WordPlacement {
  word: string
  display: string
  row: number
  col: number
  dr: number
  dc: number
}

interface WordSearchPayload {
  size: number
  grid: string[][]
  placements: WordPlacement[]
}

interface CellClue {
  entry_id: string
  text: string
  arrow: "right" | "down" | "down_right" | "right_down"
}

interface CrosswordCell {
  kind: "block" | "letter" | "clue"
  char: string
  clues: CellClue[]
}

export interface CrosswordEntry {
  id: string
  answer: string
  clue: string
  direction: "across" | "down"
}

interface CrosswordPayload {
  rows: number
  cols: number
  grid: CrosswordCell[][]
  entries: CrosswordEntry[]
}

interface MazeCell {
  n: boolean
  s: boolean
  e: boolean
  w: boolean
}

interface MazePayload {
  rows: number
  cols: number
  cells: MazeCell[][]
  solution: [number, number][]
}

interface DotPoint {
  index: number
  x: number
  y: number
}

interface DotToDotPayload {
  shape: string
  points: DotPoint[]
  closed: boolean
}

interface SudokuPayload {
  puzzle: number[][]
  solution: number[][]
}

interface CryptogramPayload {
  plaintext: string
  ciphertext: string
  attribution: string
  hints: Record<string, string>
}

const ARROW_SYMBOL: Record<CellClue["arrow"], string> = {
  right: "→",
  down: "↓",
  down_right: "↳",
  right_down: "↴",
}

export function PuzzleGridPreview({ kind, page }: { kind: string; page: PuzzlePage }) {
  const { t } = useTranslation()
  const [showSolution, setShowSolution] = useState(false)
  const [mode, setMode] = useState<"grid" | "print">("grid")

  const revId = showSolution ? page.solution_revision_id : page.puzzle_revision_id

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            size="xs"
            variant={mode === "grid" ? "default" : "outline"}
            onClick={() => setMode("grid")}
          >
            {t("puzzles.preview.interactive")}
          </Button>
          {revId && (
            <Button
              type="button"
              size="xs"
              variant={mode === "print" ? "default" : "outline"}
              onClick={() => setMode("print")}
            >
              {t("puzzles.preview.printPage")}
            </Button>
          )}
        </div>
        <Button
          type="button"
          size="xs"
          variant={showSolution ? "secondary" : "outline"}
          onClick={() => setShowSolution((s) => !s)}
        >
          {showSolution ? t("puzzles.preview.hideAnswer") : t("puzzles.preview.showAnswer")}
        </Button>
      </div>

      {mode === "print" && revId ? (
        <div className="overflow-hidden rounded-lg border bg-white">
          <ZoomableImage
            src={revisionUrl(revId)}
            alt={page.title}
            className="mx-auto max-h-[540px] w-auto object-contain"
          />
        </div>
      ) : !page.payload ? (
        <div className="rounded-lg border border-dashed p-8 text-center text-muted-foreground text-sm">
          {t("puzzles.preview.notGenerated")}
        </div>
      ) : kind === "word_search" ? (
        <WordSearchGrid
          payload={page.payload as unknown as WordSearchPayload}
          showSolution={showSolution}
        />
      ) : kind === "crossword" ? (
        <CrosswordGrid
          payload={page.payload as unknown as CrosswordPayload}
          showSolution={showSolution}
        />
      ) : kind === "maze" ? (
        <MazePreview payload={page.payload as unknown as MazePayload} showSolution={showSolution} />
      ) : kind === "dot_to_dot" ? (
        <DotToDotPreview
          payload={page.payload as unknown as DotToDotPayload}
          showSolution={showSolution}
        />
      ) : kind === "sudoku" ? (
        <SudokuPreview
          payload={page.payload as unknown as SudokuPayload}
          showSolution={showSolution}
        />
      ) : (
        <CryptogramPreview
          payload={page.payload as unknown as CryptogramPayload}
          showSolution={showSolution}
        />
      )}
    </div>
  )
}

function WordSearchGrid({
  payload,
  showSolution,
}: {
  payload: WordSearchPayload
  showSolution: boolean
}) {
  const highlighted = new Set<string>()
  if (showSolution) {
    for (const p of payload.placements ?? []) {
      for (let i = 0; i < p.word.length; i++) {
        highlighted.add(`${p.row + i * p.dr},${p.col + i * p.dc}`)
      }
    }
  }

  const cells = (payload.grid ?? []).flatMap((row, r) =>
    row.map((ch, c) => ({
      id: `ws-${r}-${c}`,
      ch,
      hit: highlighted.has(`${r},${c}`),
    })),
  )

  return (
    <div className="flex flex-col gap-4">
      <div className="overflow-x-auto rounded-lg border bg-white p-3">
        <div
          className="mx-auto grid w-fit gap-0.5 font-mono text-xs sm:text-sm"
          style={{
            gridTemplateColumns: `repeat(${payload.size}, minmax(1.35rem, 1.7rem))`,
          }}
        >
          {cells.map((item) => (
            <div
              key={item.id}
              className={cn(
                "grid aspect-square place-items-center rounded-[3px] border border-border/40 font-medium select-none",
                item.hit ? "bg-mint text-deep font-bold ring-1 ring-deep/30" : "text-ink",
              )}
            >
              {item.ch}
            </div>
          ))}
        </div>
      </div>
      {payload.placements?.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {payload.placements.map((p) => (
            <Badge key={p.word} variant="outline" className="font-mono text-xs">
              {p.display}
            </Badge>
          ))}
        </div>
      )}
    </div>
  )
}

function CrosswordGrid({
  payload,
  showSolution,
}: {
  payload: CrosswordPayload
  showSolution: boolean
}) {
  const cells = (payload.grid ?? []).flatMap((row, r) =>
    row.map((cell, c) => ({ id: `cw-${r}-${c}`, cell })),
  )

  return (
    <div className="overflow-x-auto rounded-lg border bg-white p-3">
      <div
        className="mx-auto grid w-fit border border-ink"
        style={{
          gridTemplateColumns: `repeat(${payload.cols}, minmax(2.6rem, 3.2rem))`,
        }}
      >
        {cells.map(({ id, cell }) => {
          if (cell.kind === "block") {
            return (
              <div key={id} className="aspect-square border border-ink/70 bg-deep/90" aria-hidden />
            )
          }
          if (cell.kind === "letter") {
            return (
              <div
                key={id}
                className="grid aspect-square place-items-center border border-ink/70 bg-white font-heading text-sm font-semibold text-deep"
              >
                {showSolution ? cell.char : ""}
              </div>
            )
          }
          return (
            <div
              key={id}
              className="flex aspect-square flex-col justify-center overflow-hidden border border-ink/70 bg-mint-soft px-0.5 text-center text-[8px] leading-[1.05] text-ink"
              title={cell.clues.map((cl) => cl.text).join(" / ")}
            >
              {cell.clues.map((cl) => (
                <div
                  key={cl.entry_id}
                  className="line-clamp-3 border-ink/20 not-first:border-t not-first:pt-0.5"
                >
                  <span>{cl.text}</span>{" "}
                  <span className="font-bold text-deep">{ARROW_SYMBOL[cl.arrow]}</span>
                </div>
              ))}
            </div>
          )
        })}
      </div>
    </div>
  )
}

function MazePreview({ payload, showSolution }: { payload: MazePayload; showSolution: boolean }) {
  const cell = 24
  const pad = 10
  const w = payload.cols * cell + pad * 2
  const h = payload.rows * cell + pad * 2
  const segments: { id: string; x1: number; y1: number; x2: number; y2: number }[] = []

  ;(payload.cells ?? []).forEach((row, r) => {
    row.forEach((cObj, c) => {
      const x0 = pad + c * cell
      const y0 = pad + r * cell
      const x1 = x0 + cell
      const y1 = y0 + cell
      if (cObj.n) segments.push({ id: `n-${r}-${c}`, x1: x0, y1: y0, x2: x1, y2: y0 })
      if (cObj.s) segments.push({ id: `s-${r}-${c}`, x1: x0, y1: y1, x2: x1, y2: y1 })
      if (cObj.w) segments.push({ id: `w-${r}-${c}`, x1: x0, y1: y0, x2: x0, y2: y1 })
      if (cObj.e) segments.push({ id: `e-${r}-${c}`, x1: x1, y1: y0, x2: x1, y2: y1 })
    })
  })

  const polyPoints = (payload.solution ?? [])
    .map(([r, c]) => `${pad + (c + 0.5) * cell},${pad + (r + 0.5) * cell}`)
    .join(" ")

  return (
    <div className="overflow-x-auto rounded-lg border bg-white p-4">
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className="mx-auto max-h-[420px] w-full max-w-[420px]"
        role="img"
        aria-label="Labirinto"
      >
        {showSolution && polyPoints && (
          <polyline
            points={polyPoints}
            fill="none"
            stroke="#134e4a"
            strokeWidth={4}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        )}
        {segments.map((s) => (
          <line
            key={s.id}
            x1={s.x1}
            y1={s.y1}
            x2={s.x2}
            y2={s.y2}
            stroke="#181a24"
            strokeWidth={2}
            strokeLinecap="square"
          />
        ))}
      </svg>
    </div>
  )
}

function DotToDotPreview({
  payload,
  showSolution,
}: {
  payload: DotToDotPayload
  showSolution: boolean
}) {
  const size = 400
  const pts = payload.points ?? []
  const poly = pts.map((p) => `${p.x * size},${p.y * size}`).join(" ")
  const closedPoly =
    payload.closed && pts.length ? `${poly} ${pts[0].x * size},${pts[0].y * size}` : poly

  return (
    <div className="overflow-x-auto rounded-lg border bg-white p-4">
      <svg
        viewBox={`0 0 ${size} ${size}`}
        className="mx-auto max-h-[400px] w-full max-w-[400px]"
        role="img"
        aria-label="Ligar pontos"
      >
        {showSolution && closedPoly && (
          <polyline
            points={closedPoly}
            fill="none"
            stroke="#134e4a"
            strokeWidth={3}
            strokeLinejoin="round"
          />
        )}
        {pts.map((p) => (
          <g key={p.index}>
            <circle cx={p.x * size} cy={p.y * size} r={3.5} fill="#181a24" />
            <text
              x={p.x * size + 6}
              y={p.y * size - 4}
              fontSize="10"
              fill="#43485b"
              fontFamily="sans-serif"
            >
              {p.index}
            </text>
          </g>
        ))}
      </svg>
    </div>
  )
}

function SudokuPreview({
  payload,
  showSolution,
}: {
  payload: SudokuPayload
  showSolution: boolean
}) {
  const cells = (payload.puzzle ?? []).flatMap((row, r) =>
    row.map((given, c) => ({
      id: `sd-${r}-${c}`,
      r,
      c,
      given,
      val: showSolution ? (payload.solution?.[r]?.[c] ?? given) : given,
    })),
  )

  return (
    <div className="overflow-x-auto rounded-lg border bg-white p-4">
      <div className="mx-auto grid w-fit grid-cols-9 border-2 border-ink">
        {cells.map((cell) => (
          <div
            key={cell.id}
            className={cn(
              "grid size-9 place-items-center border border-border/70 font-heading text-base",
              cell.c % 3 === 2 && cell.c !== 8 && "border-r-2 border-r-ink",
              cell.r % 3 === 2 && cell.r !== 8 && "border-b-2 border-b-ink",
              cell.given ? "font-semibold text-ink" : "font-medium text-deep bg-mint-soft/40",
            )}
          >
            {cell.val || ""}
          </div>
        ))}
      </div>
    </div>
  )
}

function CryptogramPreview({
  payload,
  showSolution,
}: {
  payload: CryptogramPayload
  showSolution: boolean
}) {
  const tokens = (payload.ciphertext ?? "").split("").map((ch, idx) => ({
    id: `cr-${idx}`,
    cipher: ch,
    plain: payload.plaintext?.[idx] ?? ch,
  }))
  const hintEntries = Object.entries(payload.hints ?? {})

  return (
    <div className="flex flex-col gap-4 rounded-lg border bg-white p-5">
      <div className="flex flex-wrap gap-y-4 gap-x-1 font-mono">
        {tokens.map((tok) =>
          /[A-Z]/.test(tok.cipher) ? (
            <div key={tok.id} className="flex w-7 flex-col items-center">
              <span
                className={cn(
                  "h-6 text-base font-semibold",
                  showSolution && !(tok.cipher in (payload.hints ?? {})) ? "text-deep" : "text-ink",
                )}
              >
                {showSolution ? tok.plain : (payload.hints?.[tok.cipher] ?? "")}
              </span>
              <span className="h-px w-5 bg-ink" />
              <span className="pt-0.5 text-xs text-ink-muted">{tok.cipher}</span>
            </div>
          ) : tok.cipher === " " ? (
            <div key={tok.id} className="w-4" />
          ) : (
            <div key={tok.id} className="flex w-4 items-start justify-center pt-1 font-semibold">
              {tok.cipher}
            </div>
          ),
        )}
      </div>
      {payload.attribution && <p className="text-xs text-ink-soft">{payload.attribution}</p>}
      {hintEntries.length > 0 && !showSolution && (
        <div className="flex flex-wrap gap-2 border-t pt-3">
          {hintEntries.map(([k, v]) => (
            <Badge key={k} variant="outline" className="font-mono text-xs">
              {k} = {v}
            </Badge>
          ))}
        </div>
      )}
    </div>
  )
}
