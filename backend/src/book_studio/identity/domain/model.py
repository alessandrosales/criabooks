"""Visual and narrative identity of one publication (ADR-0003, docs/arquitetura/contextos.md).

Kind-agnostic container: the bible and character designs are stored as documents whose
shape is owned by the Kind that produced them (e.g. ``coloring_book.brief.StoryBible``).
"""

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from typing import Any, Protocol

from book_studio.shared.ids import WorkspaceId


class SheetStatus(StrEnum):
    EMPTY = "empty"
    GENERATING = "generating"
    READY = "ready"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class Character:
    id: str
    name: str
    description: str = ""
    approved: bool = False
    design: dict[str, Any] | None = None
    design_source: str = ""
    sheet_status: SheetStatus = SheetStatus.EMPTY
    sheet_source: str = ""
    sheet_revision_id: str | None = None
    upload_revision_id: str | None = None
    error: str | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class IdentityProfile:
    publication_id: str
    workspace_id: WorkspaceId
    bible: dict[str, Any] | None = None
    # Narrative identity owned by the Kind (coloring: title, premise, synopsis, mode).
    story: dict[str, Any] = field(default_factory=dict)
    characters: tuple[Character, ...] = field(default_factory=tuple)
    anchor_revision_id: str | None = None
    font_reference_revision_id: str | None = None
    updated_at: datetime | None = None

    def character(self, character_id: str) -> Character | None:
        return next((c for c in self.characters if c.id == character_id), None)

    def with_character(self, character: Character) -> "IdentityProfile":
        """Replaces the character with the same id, or appends it."""
        found = False
        out: list[Character] = []
        for c in self.characters:
            if c.id == character.id:
                out.append(character)
                found = True
            else:
                out.append(c)
        if not found:
            out.append(character)
        return replace(self, characters=tuple(out))

    def without_character(self, character_id: str) -> "IdentityProfile":
        return replace(self, characters=tuple(c for c in self.characters if c.id != character_id))


class IdentityRepository(Protocol):
    def get(self, workspace_id: WorkspaceId, publication_id: str) -> IdentityProfile | None: ...

    def save(self, profile: IdentityProfile) -> None: ...

    def delete(self, publication_id: str) -> None: ...
