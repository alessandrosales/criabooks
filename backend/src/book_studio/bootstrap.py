"""Composition root: the only module that wires infrastructure adapters to use cases."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService, UploadPolicy
from book_studio.assets.infrastructure.local_blob_storage import LocalBlobStorage
from book_studio.assets.infrastructure.repository import SqlAssetRepository
from book_studio.config import Settings, get_settings
from book_studio.generation.application.handlers import HandlerRegistry, default_handlers
from book_studio.generation.application.service import JobService
from book_studio.generation.infrastructure.store import SqlJobStore
from book_studio.kinds.application.registry import KindRegistry, default_registry
from book_studio.models import import_all_models
from book_studio.publishing.application.service import PublicationService
from book_studio.publishing.infrastructure.repository import SqlPublicationRepository
from book_studio.shared.db import Database
from book_studio.shared.migrations import upgrade_head
from book_studio.workspace.application.service import WorkspaceService
from book_studio.workspace.infrastructure.repository import SqlWorkspaceRepository


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    db: Database
    blobs: LocalBlobStorage
    kinds: KindRegistry
    handlers: HandlerRegistry
    job_store: SqlJobStore

    # Per-request services: built around one Session (the unit of work).
    def workspace_service(self, session: Session) -> WorkspaceService:
        return WorkspaceService(SqlWorkspaceRepository(session), session)

    def asset_service(self, session: Session) -> AssetService:
        policy = UploadPolicy(max_bytes=self.settings.max_upload_bytes)
        return AssetService(SqlAssetRepository(session), self.blobs, session, policy)

    def job_service(self) -> JobService:
        return JobService(self.job_store, self.handlers)

    def publication_service(self, session: Session) -> PublicationService:
        return PublicationService(
            SqlPublicationRepository(session),
            session,
            self.kinds,
            self.asset_service(session),
            self.job_service(),
        )


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or get_settings()
    import_all_models()
    db = Database(settings.database_url)
    if settings.auto_migrate:
        upgrade_head(settings.database_url)
    runtime = Runtime(
        settings=settings,
        db=db,
        blobs=LocalBlobStorage(settings.blob_root),
        kinds=default_registry(),
        handlers=default_handlers(),
        job_store=SqlJobStore(db.sessionmaker),
    )
    with db.session() as session:
        runtime.workspace_service(session).ensure_local()
    return runtime
