from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from book_studio.assets.domain.model import Asset, AssetRevision, MediaType
from book_studio.assets.infrastructure.orm import AssetRevisionRow, AssetRow
from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import Provenance


def _asset(row: AssetRow) -> Asset:
    return Asset(
        id=row.id,
        workspace_id=WorkspaceId(row.workspace_id),
        publication_id=row.publication_id,
        media_type=MediaType(row.media_type),
        name=row.name,
        created_at=row.created_at,
    )


def _revision(row: AssetRevisionRow) -> AssetRevision:
    return AssetRevision(
        id=row.id,
        asset_id=row.asset_id,
        number=row.number,
        blob_key=row.blob_key,
        content_type=row.content_type,
        byte_size=row.byte_size,
        sha256=row.sha256,
        provenance=Provenance.from_dict(row.provenance),
        created_at=row.created_at,
    )


class SqlAssetRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, asset: Asset) -> None:
        self._s.add(
            AssetRow(
                id=asset.id,
                workspace_id=asset.workspace_id,
                publication_id=asset.publication_id,
                media_type=asset.media_type.value,
                name=asset.name,
                created_at=asset.created_at,
            )
        )

    def get(self, workspace_id: WorkspaceId, asset_id: str) -> Asset | None:
        row = self._s.get(AssetRow, asset_id)
        return _asset(row) if row is not None and row.workspace_id == workspace_id else None

    def list_for_publication(self, workspace_id: WorkspaceId, publication_id: str) -> list[Asset]:
        rows = self._s.scalars(
            select(AssetRow).where(
                AssetRow.workspace_id == workspace_id, AssetRow.publication_id == publication_id
            )
        )
        return [_asset(r) for r in rows]

    def delete(self, asset_id: str) -> None:
        self._s.execute(delete(AssetRevisionRow).where(AssetRevisionRow.asset_id == asset_id))
        self._s.execute(delete(AssetRow).where(AssetRow.id == asset_id))

    def add_revision(self, revision: AssetRevision) -> None:
        self._s.add(
            AssetRevisionRow(
                id=revision.id,
                asset_id=revision.asset_id,
                number=revision.number,
                blob_key=revision.blob_key,
                content_type=revision.content_type,
                byte_size=revision.byte_size,
                sha256=revision.sha256,
                provenance=revision.provenance.to_dict(),
                created_at=revision.created_at,
            )
        )

    def get_revision(self, workspace_id: WorkspaceId, revision_id: str) -> AssetRevision | None:
        row = self._s.execute(
            select(AssetRevisionRow)
            .join(AssetRow, AssetRow.id == AssetRevisionRow.asset_id)
            .where(AssetRevisionRow.id == revision_id, AssetRow.workspace_id == workspace_id)
        ).scalar_one_or_none()
        return _revision(row) if row is not None else None

    def list_revisions(self, asset_id: str) -> list[AssetRevision]:
        rows = self._s.scalars(
            select(AssetRevisionRow)
            .where(AssetRevisionRow.asset_id == asset_id)
            .order_by(AssetRevisionRow.number)
        )
        return [_revision(r) for r in rows]

    def next_revision_number(self, asset_id: str) -> int:
        current = self._s.scalar(
            select(func.max(AssetRevisionRow.number)).where(AssetRevisionRow.asset_id == asset_id)
        )
        return (current or 0) + 1
