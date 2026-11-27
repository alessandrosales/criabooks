"""Deterministic Brazilian "cruzadas diretas" (arrow crossword) generator (ADR-0021).

Grid representation:
- Each cell is one of:
  - ``kind="letter"``: white answer square holding one uppercase letter.
  - ``kind="clue"``: shaded clue cell holding 1 or 2 short clues with directional arrows
    pointing to the adjacent answer start (``right``, ``down``, ``down_right``, ``right_down``).
  - ``kind="block"``: solid filler cell.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.kinds.plugins._puzzles.dictionary import (
    PT_BR_DICTIONARY,
    clue_for_word,
    normalize_word,
    strip_accents_text,
    theme_fallback_words,
)

ArrowDir = Literal["right", "down", "down_right", "right_down"]
EntryDirection = Literal["across", "down"]

MAX_CLUE_CHARS = 36


class CellClue(BaseModel):
    entry_id: str
    text: str
    arrow: ArrowDir


class CrosswordCell(BaseModel):
    kind: Literal["block", "letter", "clue"] = "block"
    char: str = ""
    clues: list[CellClue] = Field(default_factory=list)


class CrosswordEntry(BaseModel):
    id: str
    answer: str
    clue: str
    direction: EntryDirection
    row: int
    col: int
    clue_row: int
    clue_col: int
    arrow: ArrowDir

    def cells(self) -> list[tuple[int, int]]:
        dr, dc = (0, 1) if self.direction == "across" else (1, 0)
        return [(self.row + i * dr, self.col + i * dc) for i in range(len(self.answer))]


class CrosswordPuzzle(BaseModel):
    rows: int
    cols: int
    seed: int
    grid: list[list[CrosswordCell]]
    entries: list[CrosswordEntry]


@dataclass(frozen=True)
class CrosswordValidation:
    ok: bool
    issues: list[str]


def _clue_candidates(
    row: int, col: int, direction: EntryDirection, rows: int, cols: int
) -> list[tuple[int, int, ArrowDir]]:
    """Adjacent cells that can hold a Brazilian direct-crossword arrow pointing to (row, col)."""
    out: list[tuple[int, int, ArrowDir]] = []
    if direction == "across":
        if col - 1 >= 0:
            out.append((row, col - 1, "right"))
        if row - 1 >= 0:
            out.append((row - 1, col, "down_right"))
    else:
        if row - 1 >= 0:
            out.append((row - 1, col, "down"))
        if col - 1 >= 0:
            out.append((row, col - 1, "right_down"))
    return out


def _can_place_entry(
    letters: list[list[str]],
    clue_counts: list[list[int]],
    word: str,
    row: int,
    col: int,
    direction: EntryDirection,
    require_cross: bool,
) -> tuple[bool, int, tuple[int, int, ArrowDir] | None]:
    rows, cols = len(letters), len(letters[0])
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    end_r = row + (len(word) - 1) * dr
    end_c = col + (len(word) - 1) * dc
    if not (0 <= row < rows and 0 <= col < cols and 0 <= end_r < rows and 0 <= end_c < cols):
        return False, 0, None

    # Cell immediately before and after the word must NOT be a letter (otherwise it merges words)
    prev_r, prev_c = row - dr, col - dc
    if 0 <= prev_r < rows and 0 <= prev_c < cols and letters[prev_r][prev_c]:
        return False, 0, None
    next_r, next_c = end_r + dr, end_c + dc
    if 0 <= next_r < rows and 0 <= next_c < cols and letters[next_r][next_c]:
        return False, 0, None

    crosses = 0
    for i, ch in enumerate(word):
        r, c = row + i * dr, col + i * dc
        # Cannot overwrite a clue cell
        if clue_counts[r][c] > 0:
            return False, 0, None
        existing = letters[r][c]
        if existing:
            if existing != ch:
                return False, 0, None
            crosses += 1
        else:
            # Side neighbors must be empty unless this cell is an intersection
            for sr, sc in ((r - dc, c - dr), (r + dc, c + dr)):
                if 0 <= sr < rows and 0 <= sc < cols and letters[sr][sc]:
                    return False, 0, None

    if require_cross and crosses == 0:
        return False, 0, None

    # Find an available clue cell with capacity < 2 and no letter
    chosen_clue: tuple[int, int, ArrowDir] | None = None
    for cr, cc, arrow in _clue_candidates(row, col, direction, rows, cols):
        if not letters[cr][cc] and clue_counts[cr][cc] < 2:
            chosen_clue = (cr, cc, arrow)
            break
    if chosen_clue is None:
        return False, 0, None

    return True, crosses, chosen_clue


def generate_crossword(
    *,
    rows: int = 13,
    cols: int = 11,
    seed: int = 1,
    theme: str = "",
    preferred_words: list[str] | None = None,
) -> CrosswordPuzzle:
    """Builds a deterministic Brazilian arrow-crossword grid using backtracking/greedy search."""
    rng = random.Random(seed)
    max_word_len = max(rows, cols) - 1

    # Assemble candidate pool: preferred/theme words first, then full pt-BR dictionary
    pool: list[str] = []
    seen: set[str] = set()

    def add_word(w: str) -> None:
        norm = normalize_word(w, strip_accents=True)
        if 3 <= len(norm) <= max_word_len and norm not in seen:
            seen.add(norm)
            pool.append(norm)

    for w in preferred_words or []:
        add_word(w)
    if theme:
        for w in theme_fallback_words(theme, count=24, max_len=max_word_len):
            add_word(w)
    dict_words = sorted(PT_BR_DICTIONARY.keys())
    rng.shuffle(dict_words)
    for w in dict_words:
        add_word(w)

    letters: list[list[str]] = [["" for _ in range(cols)] for _ in range(rows)]
    clue_counts: list[list[int]] = [[0 for _ in range(cols)] for _ in range(rows)]
    entries: list[CrosswordEntry] = []
    used: set[str] = set()

    # Place first anchor word near the upper-middle horizontally (leaving col 0 or row 0 for clue)
    anchor_candidates = [w for w in pool[:30] if 4 <= len(w) <= cols - 2]
    if not anchor_candidates:
        anchor_candidates = [w for w in pool if 3 <= len(w) <= cols - 1]
    if anchor_candidates:
        first = anchor_candidates[0]
        start_r = max(1, rows // 2)
        start_c = max(1, (cols - len(first)) // 2)
        ok, _, clue_pos = _can_place_entry(
            letters, clue_counts, first, start_r, start_c, "across", require_cross=False
        )
        if ok and clue_pos is not None:
            cr, cc, arrow = clue_pos
            for i, ch in enumerate(first):
                letters[start_r][start_c + i] = ch
            clue_counts[cr][cc] += 1
            used.add(first)
            entries.append(
                CrosswordEntry(
                    id="e1",
                    answer=first,
                    clue=clue_for_word(first),
                    direction="across",
                    row=start_r,
                    col=start_c,
                    clue_row=cr,
                    clue_col=cc,
                    arrow=arrow,
                )
            )

    # Iteratively place intersecting words across multiple passes
    target_entries = max(8, (rows * cols) // 8)
    for _pass in range(3):
        progress = False
        for word in pool:
            if len(entries) >= target_entries:
                break
            if word in used:
                continue
            best: list[tuple[int, int, int, EntryDirection, tuple[int, int, ArrowDir]]] = []
            for direction in ("across", "down"):
                d_typed: EntryDirection = "across" if direction == "across" else "down"
                for r in range(rows):
                    for c in range(cols):
                        ok, crosses, clue_pos = _can_place_entry(
                            letters, clue_counts, word, r, c, d_typed, require_cross=True
                        )
                        if ok and clue_pos is not None:
                            best.append((crosses, r, c, d_typed, clue_pos))
            if not best:
                continue
            rng.shuffle(best)
            best.sort(key=lambda item: -item[0])
            _, r, c, d_typed, (cr, cc, arrow) = best[0]
            dr, dc = (0, 1) if d_typed == "across" else (1, 0)
            for i, ch in enumerate(word):
                letters[r + i * dr][c + i * dc] = ch
            clue_counts[cr][cc] += 1
            used.add(word)
            entries.append(
                CrosswordEntry(
                    id=f"e{len(entries) + 1}",
                    answer=word,
                    clue=clue_for_word(word),
                    direction=d_typed,
                    row=r,
                    col=c,
                    clue_row=cr,
                    clue_col=cc,
                    arrow=arrow,
                )
            )
            progress = True
        if not progress or len(entries) >= target_entries:
            break

    # Build structured cell grid
    grid: list[list[CrosswordCell]] = [
        [CrosswordCell(kind="block") for _ in range(cols)] for _ in range(rows)
    ]
    for r in range(rows):
        for c in range(cols):
            if letters[r][c]:
                grid[r][c] = CrosswordCell(kind="letter", char=letters[r][c])
    for entry in entries:
        cell = grid[entry.clue_row][entry.clue_col]
        cell.kind = "clue"
        cell.clues.append(CellClue(entry_id=entry.id, text=entry.clue, arrow=entry.arrow))

    return CrosswordPuzzle(rows=rows, cols=cols, seed=seed, grid=grid, entries=entries)


def is_valid_clue(clue: str, answer: str) -> bool:
    """Checks ADR-0021 rules: non-empty, fits inside the cell, does not leak the answer or stem."""
    cleaned = clue.strip()
    if not cleaned or len(cleaned) > MAX_CLUE_CHARS:
        return False
    norm_clue = strip_accents_text(cleaned.upper())
    norm_ans = normalize_word(answer, strip_accents=True)
    if norm_ans in norm_clue:
        return False
    return not (len(norm_ans) >= 5 and norm_ans[:5] in norm_clue)


def enrich_clues_with_llm(
    puzzle: CrosswordPuzzle, *, theme: str, language: str = "pt-BR"
) -> CrosswordPuzzle:
    """Rewrites clues with the LLM when available, keeping only validated concise clues."""
    if not puzzle.entries or not available_text_providers():
        return puzzle

    answers = [e.answer for e in puzzle.entries]
    instructions = (
        "Você escreve pistas curtas para palavras cruzadas diretas brasileiras. "
        "Responda apenas em JSON no formato "
        '{"clues": {"PALAVRA": "Pista curta"}}. '
        f"Cada pista deve ter no máximo {MAX_CLUE_CHARS} caracteres, nunca conter a resposta "
        "nem a raiz dela, e ser clara para o leitor."
    )
    prompt = (
        f"Idioma: {language}. Tema geral: {theme or 'conhecimentos gerais'}. "
        f"Escreva uma pista curta para cada palavra: {', '.join(answers)}."
    )
    try:
        raw = call_text_llm(instructions, prompt)
        data: dict[str, Any] = extract_json_object(raw)
        clues_map = data.get("clues")
        if not isinstance(clues_map, dict):
            return puzzle
    except LLMError:
        return puzzle

    updated_entries: list[CrosswordEntry] = []
    clue_by_id: dict[str, str] = {}
    for entry in puzzle.entries:
        candidate = clues_map.get(entry.answer)
        new_clue = (
            candidate.strip()
            if isinstance(candidate, str) and is_valid_clue(candidate, entry.answer)
            else entry.clue
        )
        updated_entries.append(entry.model_copy(update={"clue": new_clue}))
        clue_by_id[entry.id] = new_clue

    new_grid: list[list[CrosswordCell]] = []
    for row in puzzle.grid:
        new_row: list[CrosswordCell] = []
        for cell in row:
            if cell.kind == "clue":
                new_clues = [
                    c.model_copy(update={"text": clue_by_id.get(c.entry_id, c.text)})
                    for c in cell.clues
                ]
                new_row.append(cell.model_copy(update={"clues": new_clues}))
            else:
                new_row.append(cell)
        new_grid.append(new_row)

    return puzzle.model_copy(update={"grid": new_grid, "entries": updated_entries})


def validate_crossword(puzzle: CrosswordPuzzle) -> CrosswordValidation:
    """Validates ADR-0021 invariants on a generated arrow crossword."""
    issues: list[str] = []
    covered: set[tuple[int, int]] = set()
    for entry in puzzle.entries:
        if not is_valid_clue(entry.clue, entry.answer):
            issues.append(f"Pista inválida ou longa demais para '{entry.answer}': '{entry.clue}'.")
        for i, (r, c) in enumerate(entry.cells()):
            cell = puzzle.grid[r][c]
            if cell.kind != "letter" or cell.char != entry.answer[i]:
                issues.append(f"Gabarito divergente para '{entry.answer}'.")
                break
            covered.add((r, c))

    for r in range(puzzle.rows):
        for c in range(puzzle.cols):
            if puzzle.grid[r][c].kind == "letter" and (r, c) not in covered:
                issues.append(f"Célula branca isolada em ({r + 1}, {c + 1}).")

    if not puzzle.entries:
        issues.append("Nenhuma palavra foi posicionada na grade.")

    return CrosswordValidation(ok=not issues, issues=issues)
