from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from book_studio.shared.ids import WorkspaceId


@dataclass(frozen=True, slots=True)
class Workspace:
    id: WorkspaceId
    name: str
    created_at: datetime
    # Settings that hold for every book (e.g. the AI provider and model, under "ai").
    preferences: dict[str, Any] = field(default_factory=dict)


class WorkspaceRepository(Protocol):
    def get(self, workspace_id: WorkspaceId) -> Workspace | None: ...

    def add(self, workspace: Workspace) -> None: ...

    def update(self, workspace: Workspace) -> None: ...
