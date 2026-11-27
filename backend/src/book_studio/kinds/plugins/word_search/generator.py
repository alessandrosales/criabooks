"""Deterministic word-search generator, validator and LLM word-list helper (ADR-0022)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field

from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.kinds.plugins._puzzles.dictionary import (
    PT_BR_DICTIONARY,
    blocklist_for_language,
    normalize_word,
    theme_fallback_words,
)
from book_studio.kinds.plugins.word_search.kind import Difficulty

Direction = tuple[int, int]

# ADR-0022: easy = right & down; medium = + diagonals; hard = + reversed
DIRECTIONS_BY_DIFFICULTY: dict[Difficulty, tuple[Direction, ...]] = {
    Difficulty.EASY: ((0, 1), (1, 0)),
    Difficulty.MEDIUM: ((0, 1), (1, 0), (1, 1), (-1, 1)),
    Difficulty.HARD: ((0, 1), (1, 0), (1, 1), (-1, 1), (0, -1), (-1, 0), (-1, -1), (1, -1)),
}

ALL_DIRECTIONS: tuple[Direction, ...] = (
    (0, 1),
    (1, 0),
    (1, 1),
    (-1, 1),
    (0, -1),
    (-1, 0),
    (-1, -1),
    (1, -1),
)

# Letter frequencies weighted for natural Portuguese/Latin fills (avoids weird Z/K/W clusters)
FILL_ALPHABET = "AAABCDEEEFGHIILMNNOOOPQRSTUUVX"


class WordPlacement(BaseModel):
    word: str
    display: str
    row: int
    col: int
    dr: int
    dc: int

    def cells(self) -> list[tuple[int, int]]:
        return [(self.row + i * self.dr, self.col + i * self.dc) for i in range(len(self.word))]


class WordSearchPuzzle(BaseModel):
    size: int
    difficulty: Difficulty
    strip_accents: bool
    seed: int
    grid: list[list[str]]
    placements: list[WordPlacement]
    unplaced: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class WordSearchValidation:
    ok: bool
    issues: list[str]


def _can_place(
    grid: list[list[str]], word: str, row: int, col: int, dr: int, dc: int
) -> tuple[bool, int]:
    """Returns (fits, intersection_count)."""
    size = len(grid)
    end_r = row + (len(word) - 1) * dr
    end_c = col + (len(word) - 1) * dc
    if not (0 <= end_r < size and 0 <= end_c < size):
        return False, 0
    intersections = 0
    for i, ch in enumerate(word):
        cell = grid[row + i * dr][col + i * dc]
        if cell == "":
            continue
        if cell != ch:
            return False, 0
        intersections += 1
    return True, intersections


def _count_occurrences(grid: list[list[str]], word: str) -> int:
    """Counts distinct occurrences of ``word`` in all 8 directions (deduping palindromes)."""
    size = len(grid)
    length = len(word)
    seen_spans: set[frozenset[tuple[int, int]]] = set()
    for r in range(size):
        for c in range(size):
            if grid[r][c] != word[0]:
                continue
            for dr, dc in ALL_DIRECTIONS:
                end_r = r + (length - 1) * dr
                end_c = c + (length - 1) * dc
                if not (0 <= end_r < size and 0 <= end_c < size):
                    continue
                if all(grid[r + i * dr][c + i * dc] == word[i] for i in range(1, length)):
                    span = frozenset((r + i * dr, c + i * dc) for i in range(length))
                    seen_spans.add(span)
    return len(seen_spans)


def _contains_blocked_around(
    grid: list[list[str]],
    row: int,
    col: int,
    blocklist: frozenset[str],
    placed_words: set[str],
) -> bool:
    """Checks if placing a letter at (row, col) accidentally creates a blocked word or duplicate."""
    size = len(grid)
    for dr, dc in ((0, 1), (1, 0), (1, 1), (-1, 1)):
        # Collect the full line passing through (row, col)
        r, c = row, col
        while 0 <= r - dr < size and 0 <= c - dc < size:
            r -= dr
            c -= dc
        chars: list[str] = []
        while 0 <= r < size and 0 <= c < size:
            chars.append(grid[r][c] or " ")
            r += dr
            c += dc
        line = "".join(chars)
        rev = line[::-1]
        for bad in blocklist:
            if bad in line or bad in rev:
                return True
        # Avoid accidentally duplicating any short placed word during random fill
        for word in placed_words:
            if len(word) >= 3 and (line.count(word) > 1 or rev.count(word) > 1):
                return True
    return False


def generate_word_search(
    words: list[str],
    *,
    size: int = 15,
    difficulty: Difficulty = Difficulty.MEDIUM,
    strip_accents: bool = True,
    seed: int = 1,
    language: str = "pt-BR",
) -> WordSearchPuzzle:
    """Builds a deterministic word search grid from ``words`` and ``seed``."""
    rng = random.Random(seed)
    directions = list(DIRECTIONS_BY_DIFFICULTY[difficulty])
    blocklist = blocklist_for_language(language)

    # Deduplicate and normalize while keeping display text consistent with strip_accents
    prepared: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw in words:
        norm = normalize_word(raw, strip_accents=strip_accents)
        if len(norm) < 2 or len(norm) > size or norm in seen:
            continue
        if norm in blocklist:
            continue
        seen.add(norm)
        display = norm if strip_accents else raw.strip().upper()
        prepared.append((norm, display))

    # Longest words first for much higher placement success
    prepared.sort(key=lambda item: (-len(item[0]), item[0]))

    grid: list[list[str]] = [["" for _ in range(size)] for _ in range(size)]
    placements: list[WordPlacement] = []
    unplaced: list[str] = []

    for norm, display in prepared:
        candidates: list[tuple[int, int, int, int, int]] = []
        for dr, dc in directions:
            for r in range(size):
                for c in range(size):
                    fits, cross = _can_place(grid, norm, r, c, dr, dc)
                    if fits:
                        candidates.append((cross, r, c, dr, dc))
        if not candidates:
            unplaced.append(display)
            continue
        rng.shuffle(candidates)
        # Prefer placements with intersections (cross > 0) for denser, cleaner puzzles
        candidates.sort(key=lambda item: -item[0])
        top_slice = candidates[: max(1, min(8, len(candidates)))]
        _, r, c, dr, dc = rng.choice(top_slice)
        for i, ch in enumerate(norm):
            grid[r + i * dr][c + i * dc] = ch
        placements.append(WordPlacement(word=norm, display=display, row=r, col=c, dr=dr, dc=dc))

    placed_set = {p.word for p in placements}
    letters = list(FILL_ALPHABET)
    for r in range(size):
        for c in range(size):
            if grid[r][c]:
                continue
            rng.shuffle(letters)
            chosen = letters[0]
            for ch in letters:
                grid[r][c] = ch
                if not _contains_blocked_around(grid, r, c, blocklist, placed_set):
                    chosen = ch
                    break
            grid[r][c] = chosen

    # Sort placements alphabetically for clean word list display
    placements.sort(key=lambda p: p.display)
    return WordSearchPuzzle(
        size=size,
        difficulty=difficulty,
        strip_accents=strip_accents,
        seed=seed,
        grid=grid,
        placements=placements,
        unplaced=unplaced,
    )


def validate_word_search(
    puzzle: WordSearchPuzzle, *, language: str = "pt-BR"
) -> WordSearchValidation:
    """Validates ADR-0022 invariants: exact occurrence count and clean random fill."""
    issues: list[str] = []
    blocklist = blocklist_for_language(language)

    for p in puzzle.placements:
        occurrences = _count_occurrences(puzzle.grid, p.word)
        if occurrences != 1:
            issues.append(f"Palavra '{p.display}' aparece {occurrences} vez(es) na grade.")
        for i, (r, c) in enumerate(p.cells()):
            if puzzle.grid[r][c] != p.word[i]:
                issues.append(f"Gabarito divergente para '{p.display}'.")
                break

    if puzzle.unplaced:
        joined = ", ".join(puzzle.unplaced)
        issues.append(f"{len(puzzle.unplaced)} palavra(s) não couberam na grade: {joined}.")

    for bad in blocklist:
        if len(bad) >= 4 and _count_occurrences(puzzle.grid, bad) > 0:
            issues.append("A grade contém uma sequência bloqueada no preenchimento.")
            break

    return WordSearchValidation(ok=not issues, issues=issues)


def suggest_words_for_theme(
    theme: str,
    *,
    count: int,
    max_len: int,
    language: str = "pt-BR",
    audience: str = "adultos",
    strip_accents: bool = True,
    use_llm: bool = True,
) -> list[str]:
    """Generates a thematic word list via LLM (validated), falling back to the built-in lexicon."""
    blocklist = blocklist_for_language(language)
    words: list[str] = []

    if use_llm and available_text_providers():
        instructions = (
            "Você é um editor de livros de passatempos. Responda apenas em JSON válido no formato "
            '{"words": ["PALAVRA1", "PALAVRA2"]}. Sem espaços, sem hífens, sem números, sem '
            "palavrões e sem nomes compostos."
        )
        prompt = (
            f"Gere {count + 6} palavras únicas em {language} sobre o tema '{theme}' para o público "
            f"'{audience}'. Cada palavra deve ter entre 3 e {max_len} letras."
        )
        try:
            raw = call_text_llm(instructions, prompt)
            data: dict[str, Any] = extract_json_object(raw)
            raw_list = data.get("words")
            if isinstance(raw_list, list):
                seen: set[str] = set()
                for item in raw_list:
                    if not isinstance(item, str):
                        continue
                    norm = normalize_word(item, strip_accents=strip_accents)
                    if (
                        3 <= len(norm) <= max_len
                        and norm not in seen
                        and norm not in blocklist
                        and (norm in PT_BR_DICTIONARY or len(norm) >= 4)
                    ):
                        seen.add(norm)
                        words.append(norm if strip_accents else item.strip().upper())
                    if len(words) >= count:
                        break
        except LLMError:
            words = []

    if len(words) < count:
        fallback = theme_fallback_words(theme, count=count * 2, max_len=max_len)
        seen_norm = {normalize_word(w, strip_accents=True) for w in words}
        for w in fallback:
            if len(words) >= count:
                break
            if w not in seen_norm:
                seen_norm.add(w)
                words.append(w)

    return words[:count]
