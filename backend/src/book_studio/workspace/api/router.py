from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from book_studio.web.deps import WorkspaceServiceDep

router = APIRouter(prefix="/workspace", tags=["workspace"])


class WorkspaceOut(BaseModel):
    id: str
    name: str
    created_at: datetime


@router.get("", response_model=WorkspaceOut, operation_id="getWorkspace")
def get_workspace(service: WorkspaceServiceDep) -> WorkspaceOut:
    ws = service.current()
    return WorkspaceOut(id=ws.id, name=ws.name, created_at=ws.created_at)
