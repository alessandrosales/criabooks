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


def character_to_document(c: Character) -> dict[str, Any]:
    return {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "approved": c.approved,
        "design": c.design,
        "design_source": c.design_source,
        "sheet_status": c.sheet_status.value,
        "sheet_source": c.sheet_source,
        "sheet_revision_id": c.sheet_revision_id,
        "upload_revision_id": c.upload_revision_id,
        "error": c.error,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
    }


def character_from_document(d: dict[str, Any]) -> Character:
    return Character(
        id=d["id"],
        name=d.get("name", ""),
        description=d.get("description", ""),
        approved=bool(d.get("approved", False)),
        design=d.get("design"),
        design_source=d.get("design_source", ""),
        sheet_status=SheetStatus(d.get("sheet_status", "empty")),
        sheet_source=d.get("sheet_source", ""),
        sheet_revision_id=d.get("sheet_revision_id"),
        upload_revision_id=d.get("upload_revision_id"),
        error=d.get("error"),
        updated_at=datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None,
    )


def profile_to_document(profile: IdentityProfile) -> dict[str, Any]:
    """The profile as plain JSON (what the repository stores and a book archive carries)."""
    return {
        "bible": profile.bible,
        "story": profile.story,
        "characters": [character_to_document(c) for c in profile.characters],
        "anchor_revision_id": profile.anchor_revision_id,
        "font_reference_revision_id": profile.font_reference_revision_id,
    }


def profile_from_document(
    publication_id: str,
    workspace_id: WorkspaceId,
    d: dict[str, Any],
    updated_at: datetime | None = None,
) -> IdentityProfile:
    return IdentityProfile(
        publication_id=publication_id,
        workspace_id=workspace_id,
        bible=d.get("bible"),
        story=dict(d.get("story") or {}),
        characters=tuple(character_from_document(c) for c in d.get("characters", [])),
        anchor_revision_id=d.get("anchor_revision_id"),
        font_reference_revision_id=d.get("font_reference_revision_id"),
        updated_at=updated_at,
    )


class IdentityRepository(Protocol):
    def get(self, workspace_id: WorkspaceId, publication_id: str) -> IdentityProfile | None: ...

    def save(self, profile: IdentityProfile) -> None: ...

    def delete(self, publication_id: str) -> None: ...
