"""Assets and their immutable revisions (ADR-0023)."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import Provenance


class MediaType(StrEnum):
    IMAGE = "image"
    TEXT = "text"
    DOCUMENT = "document"
    PUZZLE = "puzzle"


@dataclass(frozen=True, slots=True)
class Asset:
    id: str
    workspace_id: WorkspaceId
    publication_id: str | None
    media_type: MediaType
    name: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class AssetRevision:
    id: str
    asset_id: str
    number: int
    blob_key: str
    content_type: str
    byte_size: int
    sha256: str
    provenance: Provenance
    created_at: datetime


def blob_key_for(workspace_id: str, publication_id: str | None, asset_id: str, number: int) -> str:
    scope = publication_id or "_workspace"
    return f"{workspace_id}/{scope}/{asset_id}/{number:04d}"
