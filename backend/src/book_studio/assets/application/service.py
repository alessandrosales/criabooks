"""Asset use cases. Every generation or upload becomes a new immutable revision (ADR-0023)."""

import hashlib
from dataclasses import dataclass
from datetime import datetime

from book_studio.assets.domain.model import Asset, AssetRevision, MediaType, blob_key_for
from book_studio.assets.domain.ports import AssetRepository, BlobStorage
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId, new_id
from book_studio.shared.provenance import GeneratorSource, Provenance
from book_studio.shared.uow import UnitOfWork

__all__ = ["Asset", "AssetRevision", "AssetService", "MediaType", "UploadPolicy"]


@dataclass(frozen=True, slots=True)
class UploadPolicy:
    max_bytes: int = 25 * 1024 * 1024
    content_types: frozenset[str] = frozenset(
        {
            "image/png",
            "image/jpeg",
            "image/webp",
            "application/pdf",
            "text/plain",
            "text/markdown",
        }
    )

    def media_type_for(self, content_type: str) -> MediaType:
        if content_type.startswith("image/"):
            return MediaType.IMAGE
        if content_type.startswith("text/"):
            return MediaType.TEXT
        return MediaType.DOCUMENT


# Magic numbers of binary formats we accept, checked against the declared content type.
_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/webp": (b"RIFF",),
    "application/pdf": (b"%PDF-",),
}


class AssetService:
    def __init__(
        self,
        repo: AssetRepository,
        blobs: BlobStorage,
        uow: UnitOfWork,
        policy: UploadPolicy | None = None,
    ) -> None:
        self._repo = repo
        self._blobs = blobs
        self._uow = uow
        self._policy = policy or UploadPolicy()

    @property
    def max_upload_bytes(self) -> int:
        return self._policy.max_bytes

    def create_asset(
        self,
        workspace_id: WorkspaceId,
        media_type: MediaType,
        name: str,
        publication_id: str | None = None,
        created_at: datetime | None = None,
    ) -> Asset:
        asset = Asset(
            id=new_id(),
            workspace_id=workspace_id,
            publication_id=publication_id,
            media_type=media_type,
            name=name[:255] or "asset",
            created_at=created_at or utcnow(),
        )
        self._repo.add(asset)
        return asset

    def add_revision(
        self,
        workspace_id: WorkspaceId,
        asset_id: str,
        data: bytes,
        content_type: str,
        provenance: Provenance,
        created_at: datetime | None = None,
    ) -> AssetRevision:
        """New revision; ``created_at`` keeps the original date when a book is imported."""
        asset = self.get_asset(workspace_id, asset_id)
        number = self._repo.next_revision_number(asset.id)
        key = blob_key_for(asset.workspace_id, asset.publication_id, asset.id, number)
        self._blobs.put(key, data, content_type)
        revision = AssetRevision(
            id=new_id(),
            asset_id=asset.id,
            number=number,
            blob_key=key,
            content_type=content_type,
            byte_size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            provenance=provenance,
            created_at=created_at or utcnow(),
        )
        self._repo.add_revision(revision)
        return revision

    def upload(
        self,
        workspace_id: WorkspaceId,
        filename: str,
        data: bytes,
        content_type: str,
        publication_id: str | None = None,
    ) -> tuple[Asset, AssetRevision]:
        self._check_upload(data, content_type)
        asset = self.create_asset(
            workspace_id, self._policy.media_type_for(content_type), filename, publication_id
        )
        revision = self.add_revision(
            workspace_id,
            asset.id,
            data,
            content_type,
            Provenance(source=GeneratorSource.UPLOAD, created_at=utcnow()),
        )
        self._uow.commit()
        return asset, revision

    def _check_upload(self, data: bytes, content_type: str) -> None:
        if content_type not in self._policy.content_types:
            raise InvalidInputError(f"Tipo de arquivo não aceito: {content_type}")
        if not data:
            raise InvalidInputError("Arquivo vazio")
        if len(data) > self._policy.max_bytes:
            raise InvalidInputError("Arquivo grande demais")
        signatures = _SIGNATURES.get(content_type)
        if signatures and not data.startswith(signatures):
            raise InvalidInputError("O conteúdo não corresponde ao tipo de arquivo informado")

    def get_asset(self, workspace_id: WorkspaceId, asset_id: str) -> Asset:
        asset = self._repo.get(workspace_id, asset_id)
        if asset is None:
            raise NotFoundError("Ativo não encontrado")
        return asset

    def list_revisions(self, workspace_id: WorkspaceId, asset_id: str) -> list[AssetRevision]:
        return self._repo.list_revisions(self.get_asset(workspace_id, asset_id).id)

    def get_revision(self, workspace_id: WorkspaceId, revision_id: str) -> AssetRevision:
        revision = self._repo.get_revision(workspace_id, revision_id)
        if revision is None:
            raise NotFoundError("Revisão não encontrada")
        return revision

    def read_revision(self, workspace_id: WorkspaceId, revision_id: str) -> tuple[bytes, str]:
        revision = self.get_revision(workspace_id, revision_id)
        return self._blobs.get(revision.blob_key), revision.content_type

    def latest_by_publication(
        self, workspace_id: WorkspaceId, publication_id: str, media_type: MediaType
    ) -> list[tuple[Asset, AssetRevision]]:
        """Assets of one media type with their newest revision, newest first."""
        out: list[tuple[Asset, AssetRevision]] = []
        for asset in self._repo.list_for_publication(workspace_id, publication_id):
            if asset.media_type is not media_type:
                continue
            revisions = self._repo.list_revisions(asset.id)
            if revisions:
                out.append((asset, revisions[-1]))
        return sorted(out, key=lambda pair: pair[1].created_at, reverse=True)

    def for_publication(
        self, workspace_id: WorkspaceId, publication_id: str
    ) -> list[tuple[Asset, list[AssetRevision]]]:
        """Every asset of the publication with all its revisions, oldest first."""
        return [
            (asset, self._repo.list_revisions(asset.id))
            for asset in self._repo.list_for_publication(workspace_id, publication_id)
        ]

    def delete_for_publication(self, workspace_id: WorkspaceId, publication_id: str) -> list[str]:
        """Deletes the rows inside the caller's transaction and returns the blob keys.

        The caller commits and then calls :meth:`purge_blobs`, so a failed transaction
        never leaves rows pointing at files that are already gone.
        """
        keys: list[str] = []
        for asset in self._repo.list_for_publication(workspace_id, publication_id):
            keys.extend(r.blob_key for r in self._repo.list_revisions(asset.id))
            self._repo.delete(asset.id)
        return keys

    def purge_blobs(self, keys: list[str]) -> None:
        for key in keys:
            self._blobs.delete(key)
