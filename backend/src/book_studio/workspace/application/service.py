"""Workspace use cases. Local mode has exactly one workspace (ADR-0001)."""

from dataclasses import replace
from typing import Any

from book_studio.shared.clock import utcnow
from book_studio.shared.ids import LOCAL_WORKSPACE_ID, WorkspaceId
from book_studio.shared.uow import UnitOfWork
from book_studio.workspace.domain.model import Workspace, WorkspaceRepository

__all__ = ["Workspace", "WorkspaceService", "current_workspace_id"]


def current_workspace_id() -> WorkspaceId:
    """Resolves the caller's workspace. SaaS mode will read it from the authenticated user."""
    return LOCAL_WORKSPACE_ID


class WorkspaceService:
    def __init__(self, repo: WorkspaceRepository, uow: UnitOfWork) -> None:
        self._repo = repo
        self._uow = uow

    def ensure_local(self) -> Workspace:
        existing = self._repo.get(LOCAL_WORKSPACE_ID)
        if existing is not None:
            return existing
        workspace = Workspace(id=LOCAL_WORKSPACE_ID, name="Local", created_at=utcnow())
        self._repo.add(workspace)
        self._uow.commit()
        return workspace

    def current(self) -> Workspace:
        workspace = self._repo.get(current_workspace_id())
        return workspace if workspace is not None else self.ensure_local()

    def preference(self, key: str) -> dict[str, Any]:
        """One group of workspace preferences (e.g. ``"ai"``); empty when never set."""
        value = self.current().preferences.get(key)
        return dict(value) if isinstance(value, dict) else {}

    def set_preference(self, key: str, value: dict[str, Any]) -> dict[str, Any]:
        workspace = self.current()
        self._repo.update(replace(workspace, preferences={**workspace.preferences, key: value}))
        self._uow.commit()
        return value
