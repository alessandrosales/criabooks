from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from book_studio.shared.ids import WorkspaceId


@dataclass(frozen=True, slots=True)
class Workspace:
    id: WorkspaceId
    name: str
    created_at: datetime


class WorkspaceRepository(Protocol):
    def get(self, workspace_id: WorkspaceId) -> Workspace | None: ...

    def add(self, workspace: Workspace) -> None: ...
