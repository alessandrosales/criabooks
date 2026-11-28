"""Composition root: the only module that wires infrastructure adapters to use cases."""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService, UploadPolicy
from book_studio.assets.infrastructure.local_blob_storage import LocalBlobStorage
from book_studio.assets.infrastructure.repository import SqlAssetRepository
from book_studio.config import Settings, get_settings
from book_studio.generation.application import accounts, llm
from book_studio.generation.application.handlers import HandlerRegistry, default_handlers
from book_studio.generation.application.service import JobService
from book_studio.generation.infrastructure.store import SqlJobStore
from book_studio.identity.application.service import IdentityService
from book_studio.identity.infrastructure.repository import SqlIdentityRepository
from book_studio.kinds.application.registry import KindRegistry, default_registry
from book_studio.models import import_all_models
from book_studio.production.application.ports import PdfRasterizer, PdfxConverter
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
    pdfx: PdfxConverter
    rasterizer: PdfRasterizer | None = None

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
            self.identity_service(session),
        )

    def identity_service(self, session: Session) -> IdentityService:
        return IdentityService(SqlIdentityRepository(session), session)


def build_runtime(settings: Settings | None = None) -> Runtime:
    settings = settings or get_settings()
    import_all_models()
    db = Database(settings.database_url)
    if settings.auto_migrate:
        upgrade_head(settings.database_url)
    _install_providers(settings)
    from book_studio.production.infrastructure.pdfx import GhostscriptPdfx
    from book_studio.production.infrastructure.rasterize import GhostscriptRasterizer

    runtime = Runtime(
        settings=settings,
        db=db,
        blobs=LocalBlobStorage(settings.blob_root),
        kinds=default_registry(),
        handlers=default_handlers(),
        job_store=SqlJobStore(db.sessionmaker),
        pdfx=GhostscriptPdfx(),
        rasterizer=GhostscriptRasterizer(),
    )
    from book_studio.studio.coloring import jobs as coloring_jobs
    from book_studio.studio.comics import jobs as comics_jobs
    from book_studio.studio.prose import jobs as prose_jobs
    from book_studio.studio.puzzles import jobs as puzzles_jobs

    coloring_jobs.register(runtime.handlers, runtime)
    comics_jobs.register(runtime.handlers, runtime)
    prose_jobs.register(runtime.handlers, runtime)
    puzzles_jobs.register(runtime.handlers, runtime)
    with db.session() as session:
        runtime.workspace_service(session).ensure_local()
    return runtime


def _install_providers(settings: Settings) -> None:
    """Registers the image providers and installs the text LLM and account adapters."""
    import book_studio.generation.infrastructure.providers.gemini
    import book_studio.generation.infrastructure.providers.openai
    from book_studio.generation.infrastructure.codex_login import CodexLogin
    from book_studio.generation.infrastructure.text_llm import DefaultTextLLM

    if settings.enable_codex_provider:
        import book_studio.generation.infrastructure.providers.codex  # noqa: F401

        accounts.configure(CodexLogin())
    else:
        accounts.configure(None)
    llm.configure(DefaultTextLLM(enable_codex=settings.enable_codex_provider))
