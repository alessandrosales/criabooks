"""FastAPI dependencies shared by every context's router."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService
from book_studio.bootstrap import Runtime
from book_studio.generation.application.service import JobService
from book_studio.kinds.application.registry import KindRegistry
from book_studio.publishing.application.service import PublicationService
from book_studio.shared.ids import WorkspaceId
from book_studio.workspace.application.service import WorkspaceService, current_workspace_id


def get_runtime(request: Request) -> Runtime:
    runtime: Runtime = request.app.state.runtime
    return runtime


RuntimeDep = Annotated[Runtime, Depends(get_runtime)]


def get_session(runtime: RuntimeDep) -> Iterator[Session]:
    # Services commit explicitly; anything left uncommitted is rolled back here.
    with runtime.db.session() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
WorkspaceDep = Annotated[WorkspaceId, Depends(current_workspace_id)]


def _kinds(runtime: RuntimeDep) -> KindRegistry:
    return runtime.kinds


def _workspaces(runtime: RuntimeDep, session: SessionDep) -> WorkspaceService:
    return runtime.workspace_service(session)


def _assets(runtime: RuntimeDep, session: SessionDep) -> AssetService:
    return runtime.asset_service(session)


def _jobs(runtime: RuntimeDep) -> JobService:
    return runtime.job_service()


def _publications(runtime: RuntimeDep, session: SessionDep) -> PublicationService:
    return runtime.publication_service(session)


KindsDep = Annotated[KindRegistry, Depends(_kinds)]
WorkspaceServiceDep = Annotated[WorkspaceService, Depends(_workspaces)]
AssetsDep = Annotated[AssetService, Depends(_assets)]
JobsDep = Annotated[JobService, Depends(_jobs)]
PublicationsDep = Annotated[PublicationService, Depends(_publications)]
