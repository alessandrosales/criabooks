from datetime import datetime
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from book_studio.identity.domain.model import Character, IdentityProfile, SheetStatus
from book_studio.identity.infrastructure.orm import IdentityProfileRow
from book_studio.shared.clock import utcnow
from book_studio.shared.ids import WorkspaceId


def _char_to_dict(c: Character) -> dict[str, Any]:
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


def _char_from_dict(d: dict[str, Any]) -> Character:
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


class SqlIdentityRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def get(self, workspace_id: WorkspaceId, publication_id: str) -> IdentityProfile | None:
        row = self._s.get(IdentityProfileRow, publication_id)
        if row is None or row.workspace_id != workspace_id:
            return None
        d = row.data
        return IdentityProfile(
            publication_id=row.publication_id,
            workspace_id=WorkspaceId(row.workspace_id),
            bible=d.get("bible"),
            story=dict(d.get("story") or {}),
            characters=tuple(_char_from_dict(c) for c in d.get("characters", [])),
            anchor_revision_id=d.get("anchor_revision_id"),
            font_reference_revision_id=d.get("font_reference_revision_id"),
            updated_at=row.updated_at,
        )

    def save(self, profile: IdentityProfile) -> None:
        data = {
            "bible": profile.bible,
            "story": profile.story,
            "characters": [_char_to_dict(c) for c in profile.characters],
            "anchor_revision_id": profile.anchor_revision_id,
            "font_reference_revision_id": profile.font_reference_revision_id,
        }
        row = self._s.get(IdentityProfileRow, profile.publication_id)
        if row is None:
            self._s.add(
                IdentityProfileRow(
                    publication_id=profile.publication_id,
                    workspace_id=profile.workspace_id,
                    data=data,
                    updated_at=utcnow(),
                )
            )
        else:
            row.data = data
            row.updated_at = utcnow()

    def delete(self, publication_id: str) -> None:
        self._s.execute(
            delete(IdentityProfileRow).where(IdentityProfileRow.publication_id == publication_id)
        )
