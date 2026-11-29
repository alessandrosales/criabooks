"""Sudoku Kind (Fase 4): deterministic 9x9 generator with unique-solution verification."""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)
from book_studio.kinds.domain.matter_settings import BookMatterSettings


class SudokuDifficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


CLUES_BY_DIFFICULTY: dict[SudokuDifficulty, int] = {
    SudokuDifficulty.EASY: 40,
    SudokuDifficulty.MEDIUM: 32,
    SudokuDifficulty.HARD: 26,
}


class SudokuBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Lógica"],
        min_length=1,
        title="Seções ou níveis",
        description="Um rótulo por linha.",
    )
    audience: str = Field(default="adultos", min_length=3, title="Público")
    puzzle_count: int = Field(default=40, ge=1, le=300, title="Quantidade de sudokus")
    difficulty: SudokuDifficulty = Field(
        default=SudokuDifficulty.MEDIUM,
        title="Dificuldade",
        json_schema_extra={
            "x-enum-labels": {"easy": "Fácil", "medium": "Médio", "hard": "Difícil"}
        },
    )


class _SudokuSettingsBase(BaseModel):
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class SudokuSettings(BookMatterSettings, _SudokuSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class SudokuPuzzle(BaseModel):
    difficulty: SudokuDifficulty
    seed: int
    clues: int
    puzzle: list[list[int]]  # 0 = empty cell
    solution: list[list[int]]


@dataclass(frozen=True)
class SudokuValidation:
    ok: bool
    issues: list[str]


def _make_solved_board(rng: random.Random) -> list[list[int]]:
    """Generates a valid random 9x9 solved Sudoku via band/stack/digit permutations."""
    base = 3
    side = base * base

    def pattern(r: int, c: int) -> int:
        return (base * (r % base) + r // base + c) % side

    r_base = list(range(base))
    rows = [g * base + r for g in rng.sample(r_base, base) for r in rng.sample(r_base, base)]
    cols = [g * base + c for g in rng.sample(r_base, base) for c in rng.sample(r_base, base)]
    nums = rng.sample(range(1, side + 1), side)
    return [[nums[pattern(r, c)] for c in cols] for r in rows]


def _count_solutions(board: list[list[int]], limit: int = 2) -> int:
    """Backtracking solver that stops as soon as ``limit`` solutions are found."""
    best_cell: tuple[int, int] | None = None
    best_candidates: list[int] | None = None

    for r in range(9):
        for c in range(9):
            if board[r][c] != 0:
                continue
            used = set(board[r]) | {board[i][c] for i in range(9)}
            br, bc = (r // 3) * 3, (c // 3) * 3
            for i in range(br, br + 3):
                for j in range(bc, bc + 3):
                    used.add(board[i][j])
            cands = [v for v in range(1, 10) if v not in used]
            if not cands:
                return 0
            if best_candidates is None or len(cands) < len(best_candidates):
                best_cell = (r, c)
                best_candidates = cands
                if len(cands) == 1:
                    break
        if best_candidates is not None and len(best_candidates) == 1:
            break

    if best_cell is None or best_candidates is None:
        return 1

    r, c = best_cell
    total = 0
    for val in best_candidates:
        board[r][c] = val
        total += _count_solutions(board, limit - total)
        board[r][c] = 0
        if total >= limit:
            return total
    return total


def generate_sudoku(
    *,
    difficulty: SudokuDifficulty = SudokuDifficulty.MEDIUM,
    seed: int = 1,
) -> SudokuPuzzle:
    """Builds a deterministic 9x9 Sudoku guaranteed to have a unique solution."""
    rng = random.Random(seed)
    solution = _make_solved_board(rng)
    puzzle = [row[:] for row in solution]
    target_clues = max(17, CLUES_BY_DIFFICULTY[difficulty])

    positions = [(r, c) for r in range(9) for c in range(9)]
    rng.shuffle(positions)
    clues = 81
    for r, c in positions:
        if clues <= target_clues:
            break
        backup = puzzle[r][c]
        puzzle[r][c] = 0
        if _count_solutions(puzzle, limit=2) == 1:
            clues -= 1
        else:
            puzzle[r][c] = backup

    return SudokuPuzzle(
        difficulty=difficulty,
        seed=seed,
        clues=clues,
        puzzle=puzzle,
        solution=solution,
    )


def validate_sudoku(puzzle: SudokuPuzzle) -> SudokuValidation:
    """Validates >= 17 clues and exact unique solution."""
    issues: list[str] = []
    if puzzle.clues < 17:
        issues.append(f"Sudoku com apenas {puzzle.clues} pistas (mínimo matemático: 17).")
    copy = [row[:] for row in puzzle.puzzle]
    sols = _count_solutions(copy, limit=2)
    if sols != 1:
        issues.append(f"Sudoku sem solução única (encontradas: {sols}).")
    return SudokuValidation(ok=not issues, issues=issues)


class SudokuKind:
    descriptor = KindDescriptor(
        key="sudoku",
        label="Sudoku",
        description="Grades 9x9 com solução única verificada e gabarito automático.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL,),
    )
    briefing_schema = SudokuBriefing
    settings_schema = SudokuSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
