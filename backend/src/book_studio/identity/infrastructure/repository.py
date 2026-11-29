from sqlalchemy import delete
from sqlalchemy.orm import Session

from book_studio.identity.domain.model import (
    IdentityProfile,
    profile_from_document,
    profile_to_document,
)
from book_studio.identity.infrastructure.orm import IdentityProfileRow
from book_studio.shared.clock import utcnow
from book_studio.shared.ids import WorkspaceId


class SqlIdentityRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def get(self, workspace_id: WorkspaceId, publication_id: str) -> IdentityProfile | None:
        row = self._s.get(IdentityProfileRow, publication_id)
        if row is None or row.workspace_id != workspace_id:
            return None
        return profile_from_document(
            row.publication_id, WorkspaceId(row.workspace_id), row.data, row.updated_at
        )

    def save(self, profile: IdentityProfile) -> None:
        data = profile_to_document(profile)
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
