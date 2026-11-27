from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, Response, UploadFile
from pydantic import BaseModel

from book_studio.assets.application.service import Asset, AssetRevision
from book_studio.web.deps import AssetsDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/assets", tags=["assets"], responses=ERROR_RESPONSES)

_READ_CHUNK = 1024 * 1024


class AssetOut(BaseModel):
    id: str
    publication_id: str | None
    media_type: str
    name: str
    created_at: datetime

    @classmethod
    def of(cls, a: Asset) -> "AssetOut":
        return cls(
            id=a.id,
            publication_id=a.publication_id,
            media_type=a.media_type.value,
            name=a.name,
            created_at=a.created_at,
        )


class RevisionOut(BaseModel):
    id: str
    asset_id: str
    number: int
    content_type: str
    byte_size: int
    sha256: str
    provenance: dict[str, Any]
    created_at: datetime

    @classmethod
    def of(cls, r: AssetRevision) -> "RevisionOut":
        return cls(
            id=r.id,
            asset_id=r.asset_id,
            number=r.number,
            content_type=r.content_type,
            byte_size=r.byte_size,
            sha256=r.sha256,
            provenance=r.provenance.to_dict(),
            created_at=r.created_at,
        )


class UploadOut(BaseModel):
    asset: AssetOut
    revision: RevisionOut


@router.post("", response_model=UploadOut, status_code=201, operation_id="uploadAsset")
async def upload_asset(
    ws: WorkspaceDep,
    assets: AssetsDep,
    file: Annotated[UploadFile, File()],
    publication_id: Annotated[str | None, Form()] = None,
) -> UploadOut:
    # Read at most limit+1 bytes so an oversized upload is rejected without buffering it all.
    limit = assets.max_upload_bytes
    chunks: list[bytes] = []
    total = 0
    while total <= limit:
        chunk = await file.read(_READ_CHUNK)
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    asset, revision = assets.upload(
        ws,
        file.filename or "upload",
        b"".join(chunks),
        file.content_type or "application/octet-stream",
        publication_id,
    )
    return UploadOut(asset=AssetOut.of(asset), revision=RevisionOut.of(revision))


@router.get("/{asset_id}", response_model=AssetOut, operation_id="getAsset")
def get_asset(asset_id: str, ws: WorkspaceDep, assets: AssetsDep) -> AssetOut:
    return AssetOut.of(assets.get_asset(ws, asset_id))


@router.get("/{asset_id}/revisions", response_model=list[RevisionOut], operation_id="listRevisions")
def list_revisions(asset_id: str, ws: WorkspaceDep, assets: AssetsDep) -> list[RevisionOut]:
    return [RevisionOut.of(r) for r in assets.list_revisions(ws, asset_id)]


@router.get(
    "/revisions/{revision_id}/content",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
    operation_id="getRevisionContent",
)
def revision_content(revision_id: str, ws: WorkspaceDep, assets: AssetsDep) -> Response:
    data, content_type = assets.read_revision(ws, revision_id)
    return Response(
        content=data,
        media_type=content_type,
        headers={
            # Revisions are immutable: safe to cache forever.
            "Cache-Control": "private, max-age=31536000, immutable",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "inline",
        },
    )
