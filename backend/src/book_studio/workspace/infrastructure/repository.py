from sqlalchemy.orm import Session

from book_studio.shared.ids import WorkspaceId
from book_studio.workspace.domain.model import Workspace
from book_studio.workspace.infrastructure.orm import WorkspaceRow


class SqlWorkspaceRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def get(self, workspace_id: WorkspaceId) -> Workspace | None:
        row = self._s.get(WorkspaceRow, workspace_id)
        if row is None:
            return None
        return Workspace(id=WorkspaceId(row.id), name=row.name, created_at=row.created_at)

    def add(self, workspace: Workspace) -> None:
        self._s.add(
            WorkspaceRow(id=workspace.id, name=workspace.name, created_at=workspace.created_at)
        )
