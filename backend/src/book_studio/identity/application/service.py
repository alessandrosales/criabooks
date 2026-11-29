"""Identity use cases: the publication's bible, cast and style anchor."""

from dataclasses import replace
from typing import Any

from book_studio.identity.domain.model import (
    Character,
    IdentityProfile,
    IdentityRepository,
    SheetStatus,
    profile_from_document,
    profile_to_document,
)
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId, new_id
from book_studio.shared.uow import UnitOfWork

__all__ = ["Character", "IdentityProfile", "IdentityService", "SheetStatus"]


class IdentityService:
    def __init__(self, repo: IdentityRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow

    def get(self, ws: WorkspaceId, publication_id: str) -> IdentityProfile:
        return self._repo.get(ws, publication_id) or IdentityProfile(publication_id, ws)

    def save(self, profile: IdentityProfile, *, commit: bool = True) -> IdentityProfile:
        """``commit=False`` leaves the write in the caller's transaction (book import)."""
        profile = replace(profile, updated_at=utcnow())
        self._repo.save(profile)
        if commit:
            self._uow.commit()
        return profile

    def document(self, ws: WorkspaceId, publication_id: str) -> dict[str, Any]:
        """The profile as plain JSON, as a book archive carries it."""
        return profile_to_document(self.get(ws, publication_id))

    def restore(
        self, ws: WorkspaceId, publication_id: str, document: dict[str, Any]
    ) -> IdentityProfile:
        """Writes a profile from its document inside the caller's transaction (no commit)."""
        return self.save(profile_from_document(publication_id, ws, document), commit=False)

    def set_bible(
        self, ws: WorkspaceId, publication_id: str, bible: dict[str, Any] | None
    ) -> IdentityProfile:
        return self.save(replace(self.get(ws, publication_id), bible=bible))

    def set_anchor(
        self, ws: WorkspaceId, publication_id: str, revision_id: str | None
    ) -> IdentityProfile:
        return self.save(replace(self.get(ws, publication_id), anchor_revision_id=revision_id))

    def set_font_reference(
        self, ws: WorkspaceId, publication_id: str, revision_id: str | None
    ) -> IdentityProfile:
        return self.save(
            replace(self.get(ws, publication_id), font_reference_revision_id=revision_id)
        )

    def add_character(
        self, ws: WorkspaceId, publication_id: str, name: str, description: str = ""
    ) -> Character:
        name = name.strip()
        if not name or len(name) > 80:
            raise InvalidInputError("O nome do personagem deve ter entre 1 e 80 caracteres")
        character = Character(
            id=new_id(), name=name, description=description.strip()[:600], updated_at=utcnow()
        )
        self.save(self.get(ws, publication_id).with_character(character))
        return character

    def get_character(self, ws: WorkspaceId, publication_id: str, character_id: str) -> Character:
        character = self.get(ws, publication_id).character(character_id)
        if character is None:
            raise NotFoundError("Personagem não encontrado nesta publicação")
        return character

    def update_character(
        self, ws: WorkspaceId, publication_id: str, character: Character
    ) -> Character:
        character = replace(character, updated_at=utcnow())
        self.save(self.get(ws, publication_id).with_character(character))
        return character

    def remove_character(self, ws: WorkspaceId, publication_id: str, character_id: str) -> None:
        self.get_character(ws, publication_id, character_id)
        self.save(self.get(ws, publication_id).without_character(character_id))

    def delete_for_publication(self, publication_id: str) -> None:
        """Runs inside the caller's transaction (publication delete)."""
        self._repo.delete(publication_id)
