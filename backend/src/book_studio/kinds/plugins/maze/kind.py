"""Maze Kind (Fase 4): perfect spanning-tree mazes (recursive backtracker / Kruskal)."""

from __future__ import annotations

import random
from collections import deque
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


class MazeAlgorithm(StrEnum):
    BACKTRACKER = "backtracker"
    KRUSKAL = "kruskal"


class MazeBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Aventura"],
        min_length=1,
        title="Temas",
        description="Um tema por linha para nomear os labirintos.",
    )
    audience: str = Field(default="crianças", min_length=3, title="Público")
    puzzle_count: int = Field(default=30, ge=1, le=300, title="Quantidade de labirintos")


class _MazeSettingsBase(BaseModel):
    rows: int = Field(default=15, ge=5, le=35, title="Linhas")
    cols: int = Field(default=15, ge=5, le=35, title="Colunas")
    algorithm: MazeAlgorithm = Field(
        default=MazeAlgorithm.BACKTRACKER,
        title="Algoritmo",
        json_schema_extra={
            "x-enum-labels": {
                "backtracker": "Corredores longos (Backtracker)",
                "kruskal": "Mais becos (Kruskal)",
            }
        },
    )
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class MazeSettings(BookMatterSettings, _MazeSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class MazeCell(BaseModel):
    n: bool = True  # North wall
    s: bool = True  # South wall
    e: bool = True  # East wall
    w: bool = True  # West wall


class MazePuzzle(BaseModel):
    rows: int
    cols: int
    algorithm: MazeAlgorithm
    seed: int
    cells: list[list[MazeCell]]
    start: tuple[int, int]
    end: tuple[int, int]
    solution: list[tuple[int, int]]


@dataclass(frozen=True)
class MazeValidation:
    ok: bool
    issues: list[str]


_DIRS = (
    (-1, 0, "n", "s"),
    (1, 0, "s", "n"),
    (0, 1, "e", "w"),
    (0, -1, "w", "e"),
)


def _solve_maze(
    cells: list[list[MazeCell]], start: tuple[int, int], end: tuple[int, int]
) -> tuple[list[tuple[int, int]], int]:
    """BFS solver returning (shortest_path, reachable_cell_count)."""
    rows, cols = len(cells), len(cells[0])
    queue: deque[tuple[int, int]] = deque([start])
    parent: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    while queue:
        r, c = queue.popleft()
        cell = cells[r][c]
        for dr, dc, wall, _ in _DIRS:
            if getattr(cell, wall):
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in parent:
                parent[(nr, nc)] = (r, c)
                queue.append((nr, nc))
    if end not in parent:
        return [], len(parent)
    path: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = end
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path, len(parent)


def generate_maze(
    *,
    rows: int = 15,
    cols: int = 15,
    algorithm: MazeAlgorithm = MazeAlgorithm.BACKTRACKER,
    seed: int = 1,
) -> MazePuzzle:
    """Generates a deterministic perfect maze (1 unique path, no isolated regions)."""
    rng = random.Random(seed)
    cells = [[MazeCell() for _ in range(cols)] for _ in range(rows)]

    if algorithm is MazeAlgorithm.BACKTRACKER:
        visited = [[False for _ in range(cols)] for _ in range(rows)]
        stack: list[tuple[int, int]] = [(0, 0)]
        visited[0][0] = True
        while stack:
            r, c = stack[-1]
            neighbors = []
            for dr, dc, wall, opp in _DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and not visited[nr][nc]:
                    neighbors.append((nr, nc, wall, opp))
            if not neighbors:
                stack.pop()
                continue
            nr, nc, wall, opp = rng.choice(neighbors)
            setattr(cells[r][c], wall, False)
            setattr(cells[nr][nc], opp, False)
            visited[nr][nc] = True
            stack.append((nr, nc))
    else:
        # Randomized Kruskal with union-find
        parent: dict[tuple[int, int], tuple[int, int]] = {
            (r, c): (r, c) for r in range(rows) for c in range(cols)
        }

        def find(x: tuple[int, int]) -> tuple[int, int]:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        edges: list[tuple[int, int, int, int, str, str]] = []
        for r in range(rows):
            for c in range(cols):
                if r + 1 < rows:
                    edges.append((r, c, r + 1, c, "s", "n"))
                if c + 1 < cols:
                    edges.append((r, c, r, c + 1, "e", "w"))
        rng.shuffle(edges)
        for r, c, nr, nc, wall, opp in edges:
            ra, rb = find((r, c)), find((nr, nc))
            if ra != rb:
                parent[ra] = rb
                setattr(cells[r][c], wall, False)
                setattr(cells[nr][nc], opp, False)

    start = (0, 0)
    end = (rows - 1, cols - 1)
    cells[start[0]][start[1]].w = False
    cells[end[0]][end[1]].e = False
    solution, _ = _solve_maze(cells, start, end)
    return MazePuzzle(
        rows=rows,
        cols=cols,
        algorithm=algorithm,
        seed=seed,
        cells=cells,
        start=start,
        end=end,
        solution=solution,
    )


def validate_maze(puzzle: MazePuzzle) -> MazeValidation:
    """Checks spanning-tree perfection: all cells reachable and valid start→end path."""
    issues: list[str] = []
    path, reachable = _solve_maze(puzzle.cells, puzzle.start, puzzle.end)
    total = puzzle.rows * puzzle.cols
    if reachable != total:
        issues.append(f"Labirinto desconexo: apenas {reachable} de {total} células acessíveis.")
    if not path:
        issues.append("Não há caminho entre a entrada e a saída.")
    return MazeValidation(ok=not issues, issues=issues)


class MazeKind:
    descriptor = KindDescriptor(
        key="maze",
        label="Labirinto",
        description="Labirintos perfeitos por seed com solução garantida e gabarito.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL,),
    )
    briefing_schema = MazeBriefing
    settings_schema = MazeSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
