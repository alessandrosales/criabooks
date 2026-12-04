"""Visual memory of a book: which approved scenes guide the next drawing."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Scene:
    """An approved drawing that comes before the one being made."""

    revision_id: str
    cast: frozenset[str]


def best_match(cast: frozenset[str], earlier: Sequence[Scene]) -> str | None:
    """Scene sharing most of ``cast``. Ties go to the earliest, so small drifts never add up."""
    best = max(earlier, key=lambda s: len(s.cast & cast), default=None)
    return best.revision_id if best is not None and best.cast & cast else None


def scenes_for(cast: frozenset[str], earlier: Sequence[Scene]) -> list[str]:
    """Best match for the cast plus the scene right before (``earlier`` is in reading order)."""
    picks = [best_match(cast, earlier), earlier[-1].revision_id if earlier else None]
    return list(dict.fromkeys(p for p in picks if p is not None))
