"""Publication use cases. Talks to other contexts only through their application layer."""

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import IO, Any

from book_studio.assets.application.service import AssetService
from book_studio.generation.application.service import JobService
from book_studio.identity.application.service import IdentityService
from book_studio.kinds.application.registry import KindRegistry
from book_studio.publishing.application.archive import PublicationArchiver, archive_filename
from book_studio.publishing.domain.model import (
    Block,
    Page,
    PageTree,
    Publication,
    PublicationStatus,
    PublicationTree,
    Section,
    SectionRole,
    SectionTree,
    check_block_type,
    check_language,
    check_title,
)
from book_studio.publishing.domain.ports import PublicationRepository
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId, new_id
from book_studio.shared.uow import UnitOfWork

__all__ = [
    "Block",
    "Page",
    "Publication",
    "PublicationService",
    "PublicationStatus",
    "PublicationSummary",
    "PublicationTree",
    "Section",
    "SectionRole",
]

_NOT_FOUND = "Publicação não encontrada"


@dataclass(frozen=True, slots=True)
class PublicationSummary:
    publication: Publication
    page_count: int
    thumbnail_revision_id: str | None = None


class PublicationService:
    def __init__(
        self,
        repo: PublicationRepository,
        uow: UnitOfWork,
        kinds: KindRegistry,
        assets: AssetService,
        jobs: JobService,
        identity: IdentityService,
    ) -> None:
        self._repo = repo
        self._uow = uow
        self._kinds = kinds
        self._assets = assets
        self._jobs = jobs
        self._identity = identity
        self._archiver = PublicationArchiver(repo, uow, kinds, assets, identity)

    # queries ----------------------------------------------------------------
    def summaries(self, ws: WorkspaceId) -> list[PublicationSummary]:
        pubs = self._repo.list_for_workspace(ws)
        ids = [p.id for p in pubs]
        counts = self._repo.page_counts(ids)
        thumbs = self._repo.thumbnails(ids)
        return [PublicationSummary(p, counts.get(p.id, 0), thumbs.get(p.id)) for p in pubs]

    def get(self, ws: WorkspaceId, publication_id: str) -> Publication:
        pub = self._repo.get(ws, publication_id)
        if pub is None:
            raise NotFoundError(_NOT_FOUND)
        return pub

    def tree(self, ws: WorkspaceId, publication_id: str) -> PublicationTree:
        pub = self.get(ws, publication_id)
        sections = self._repo.list_sections(pub.id)
        pages = self._repo.list_pages([s.id for s in sections])
        blocks = self._repo.list_blocks([p.id for p in pages])
        blocks_by_page: dict[str, list[Block]] = defaultdict(list)
        for b in blocks:
            blocks_by_page[b.page_id].append(b)
        pages_by_section: dict[str, list[PageTree]] = defaultdict(list)
        for p in pages:
            pages_by_section[p.section_id].append(PageTree(p, blocks_by_page[p.id]))
        return PublicationTree(pub, [SectionTree(s, pages_by_section[s.id]) for s in sections])

    # publication commands ---------------------------------------------------
    def create(
        self,
        ws: WorkspaceId,
        kind: str,
        title: str,
        language: str = "pt-BR",
        briefing: dict[str, Any] | None = None,
    ) -> PublicationTree:
        descriptor = self._kinds.descriptor(kind)
        now = utcnow()
        pub = Publication(
            id=new_id(),
            workspace_id=ws,
            kind=kind,
            title=check_title(title),
            language=check_language(language),
            status=PublicationStatus.DRAFT,
            current_stage=descriptor.stages[0].value,
            briefing=self._kinds.validate_briefing(kind, briefing) if briefing else None,
            settings=self._kinds.default_settings(kind),
            created_at=now,
            updated_at=now,
        )
        self._repo.add(pub)
        self._repo.add_section(
            Section(new_id(), pub.id, kind, SectionRole.BODY, "Miolo", position=0)
        )
        self._uow.commit()
        return self.tree(ws, pub.id)

    def update(
        self,
        ws: WorkspaceId,
        publication_id: str,
        *,
        title: str | None = None,
        language: str | None = None,
        status: PublicationStatus | None = None,
    ) -> Publication:
        pub = self.get(ws, publication_id)
        pub = replace(
            pub,
            title=check_title(title) if title is not None else pub.title,
            language=check_language(language) if language is not None else pub.language,
            status=status or pub.status,
            updated_at=utcnow(),
        )
        return self._save(pub)

    def kind_change_blocker(self, ws: WorkspaceId, publication_id: str) -> str | None:
        """Why the publication can no longer switch Kind, or None while it is still empty."""
        tree = self.tree(ws, publication_id)
        for st in tree.sections:
            for pt in st.pages:
                if pt.blocks or st.section.role is not SectionRole.COVER:
                    return "O livro já tem roteiro ou páginas."
        identity = self._identity.get(ws, publication_id)
        if identity.bible or identity.characters or identity.anchor_revision_id:
            return "O livro já tem guia da história, elenco ou âncora."
        return None

    def change_kind(self, ws: WorkspaceId, publication_id: str, kind: str) -> PublicationTree:
        """Switches an empty publication to another Kind (briefing and settings start over)."""
        pub = self.get(ws, publication_id)
        if kind == pub.kind:
            return self.tree(ws, publication_id)
        descriptor = self._kinds.descriptor(kind)
        blocker = self.kind_change_blocker(ws, publication_id)
        if blocker:
            raise InvalidInputError(
                f"Não dá para trocar o tipo: {blocker} Crie um livro novo para usar outro tipo."
            )
        for section in self._repo.list_sections(pub.id):
            self._repo.delete_section(section.id)
        self._repo.add_section(
            Section(new_id(), pub.id, kind, SectionRole.BODY, "Miolo", position=0)
        )
        self._save(
            replace(
                pub,
                kind=kind,
                briefing=None,
                settings=self._kinds.default_settings(kind),
                current_stage=descriptor.stages[0].value,
                status=PublicationStatus.DRAFT,
                updated_at=utcnow(),
            )
        )
        return self.tree(ws, publication_id)

    def set_briefing(
        self, ws: WorkspaceId, publication_id: str, data: dict[str, Any]
    ) -> Publication:
        pub = self.get(ws, publication_id)
        briefing = self._kinds.validate_briefing(pub.kind, data)
        return self._save(replace(pub, briefing=briefing, updated_at=utcnow()))

    def set_settings(
        self, ws: WorkspaceId, publication_id: str, data: dict[str, Any]
    ) -> Publication:
        pub = self.get(ws, publication_id)
        settings = self._kinds.validate_settings(pub.kind, data)
        return self._save(replace(pub, settings=settings, updated_at=utcnow()))

    def set_stage(self, ws: WorkspaceId, publication_id: str, stage: str) -> Publication:
        pub = self.get(ws, publication_id)
        allowed = [s.value for s in self._kinds.descriptor(pub.kind).stages]
        if stage not in allowed:
            raise InvalidInputError(f"Etapa {stage!r} não existe para este Tipo")
        status = pub.status
        if status is not PublicationStatus.ARCHIVED:
            if stage == "export":
                status = PublicationStatus.READY
            elif stage != "briefing" and status is PublicationStatus.DRAFT:
                status = PublicationStatus.IN_PROGRESS
        return self._save(replace(pub, current_stage=stage, status=status, updated_at=utcnow()))

    # archive (export / import one book) -------------------------------------
    def export_archive(self, ws: WorkspaceId, publication_id: str, out: IO[bytes]) -> str:
        """Writes the book's ``.zip`` to ``out`` and returns a file name for it."""
        tree = self.tree(ws, publication_id)
        self._archiver.export(ws, tree, out)
        return archive_filename(tree.publication.title)

    def import_archive(self, ws: WorkspaceId, src: IO[bytes]) -> PublicationTree:
        """Creates a new publication from a book ``.zip`` (all or nothing)."""
        return self.tree(ws, self._archiver.import_(ws, src))

    def delete(self, ws: WorkspaceId, publication_id: str) -> None:
        pub = self.get(ws, publication_id)
        self._jobs.cancel_for_publication(ws, pub.id)
        blob_keys = self._assets.delete_for_publication(ws, pub.id)
        self._identity.delete_for_publication(pub.id)
        self._repo.delete(pub.id)
        self._uow.commit()
        self._assets.purge_blobs(blob_keys)

    # structure commands -----------------------------------------------------
    def add_section(
        self,
        ws: WorkspaceId,
        publication_id: str,
        role: SectionRole,
        title: str,
        kind: str | None = None,
    ) -> Section:
        pub = self.get(ws, publication_id)
        section_kind = kind or pub.kind
        self._kinds.descriptor(section_kind)  # typed sections must use a known Kind (ADR-0020)
        section = Section(
            new_id(),
            pub.id,
            section_kind,
            role,
            check_title(title),
            self._repo.next_section_position(pub.id),
        )
        self._repo.add_section(section)
        self._touch(pub)
        return section

    def delete_section(self, ws: WorkspaceId, section_id: str) -> None:
        section, pub = self._section(ws, section_id)
        self._repo.delete_section(section.id)
        self._touch(pub)

    def add_page(
        self,
        ws: WorkspaceId,
        section_id: str,
        template: str | None = None,
        data: dict[str, Any] | None = None,
    ) -> Page:
        section, pub = self._section(ws, section_id)
        page = Page(
            new_id(), section.id, self._repo.next_page_position(section.id), template, data or {}
        )
        self._repo.add_page(page)
        self._touch(pub)
        return page

    def get_page(self, ws: WorkspaceId, page_id: str) -> Page:
        return self._page(ws, page_id)[0]

    def update_page(
        self,
        ws: WorkspaceId,
        page_id: str,
        *,
        data: dict[str, Any] | None = None,
        template: str | None = None,
        commit: bool = True,
    ) -> Page:
        page, pub = self._page(ws, page_id)
        page = replace(
            page,
            data=data if data is not None else page.data,
            template=template if template is not None else page.template,
        )
        self._repo.update_page(page)
        if commit:
            self._touch(pub)
        return page

    def ensure_section(
        self, ws: WorkspaceId, publication_id: str, role: SectionRole, title: str
    ) -> Section:
        """The first section with ``role``, created (with the publication's Kind) if missing."""
        pub = self.get(ws, publication_id)
        for section in self._repo.list_sections(pub.id):
            if section.role is role:
                return section
        return self.add_section(ws, publication_id, role, title)

    def replace_pages(
        self,
        ws: WorkspaceId,
        section_id: str,
        pages: list[dict[str, Any]],
        template: str | None = None,
    ) -> list[Page]:
        """Drops the section's pages (and blocks) and creates one page per ``data`` dict."""
        section, pub = self._section(ws, section_id)
        for old in self._repo.list_pages([section.id]):
            self._repo.delete_page(old.id)
        created = [Page(new_id(), section.id, i, template, dict(d)) for i, d in enumerate(pages)]
        for page in created:
            self._repo.add_page(page)
        self._touch(pub)
        return created

    def page_blocks(self, ws: WorkspaceId, page_id: str) -> list[Block]:
        page, _ = self._page(ws, page_id)
        return self._repo.list_blocks([page.id])

    def delete_page(self, ws: WorkspaceId, page_id: str) -> None:
        page, pub = self._page(ws, page_id)
        self._repo.delete_page(page.id)
        self._touch(pub)

    def add_block(
        self,
        ws: WorkspaceId,
        page_id: str,
        block_type: str,
        data: dict[str, Any] | None = None,
        revision_id: str | None = None,
    ) -> Block:
        page, pub = self._page(ws, page_id)
        asset_id = self._asset_of(ws, pub, revision_id) if revision_id else None
        block = Block(
            new_id(),
            page.id,
            check_block_type(block_type),
            self._repo.next_block_position(page.id),
            data or {},
            asset_id,
            revision_id,
        )
        self._repo.add_block(block)
        self._touch(pub)
        return block

    def update_block(
        self,
        ws: WorkspaceId,
        block_id: str,
        *,
        data: dict[str, Any] | None = None,
        revision_id: str | None = None,
    ) -> Block:
        block, pub = self._block(ws, block_id)
        if revision_id is not None:
            asset_id = self._asset_of(ws, pub, revision_id)
            if block.asset_id is not None and asset_id != block.asset_id:
                raise InvalidInputError("A revisão pertence a outro ativo")
            block = replace(block, asset_id=asset_id, revision_id=revision_id)
        if data is not None:
            block = replace(block, data=data)
        self._repo.update_block(block)
        self._touch(pub)
        return block

    def delete_block(self, ws: WorkspaceId, block_id: str) -> None:
        block, pub = self._block(ws, block_id)
        self._repo.delete_block(block.id)
        self._touch(pub)

    # helpers ----------------------------------------------------------------
    def _save(self, pub: Publication) -> Publication:
        self._repo.update(pub)
        self._uow.commit()
        return pub

    def _touch(self, pub: Publication) -> None:
        self._save(replace(pub, updated_at=utcnow()))

    def _asset_of(self, ws: WorkspaceId, pub: Publication, revision_id: str) -> str:
        revision = self._assets.get_revision(ws, revision_id)
        asset = self._assets.get_asset(ws, revision.asset_id)
        if asset.publication_id not in (None, pub.id):
            raise InvalidInputError("A revisão pertence a outra publicação")
        return asset.id

    def _section(self, ws: WorkspaceId, section_id: str) -> tuple[Section, Publication]:
        section = self._repo.get_section(section_id)
        pub = self._repo.get(ws, section.publication_id) if section else None
        if section is None or pub is None:
            raise NotFoundError("Seção não encontrada")
        return section, pub

    def _page(self, ws: WorkspaceId, page_id: str) -> tuple[Page, Publication]:
        page = self._repo.get_page(page_id)
        if page is None:
            raise NotFoundError("Página não encontrada")
        try:
            _, pub = self._section(ws, page.section_id)
        except NotFoundError as exc:
            raise NotFoundError("Página não encontrada") from exc
        return page, pub

    def _block(self, ws: WorkspaceId, block_id: str) -> tuple[Block, Publication]:
        block = self._repo.get_block(block_id)
        if block is None:
            raise NotFoundError("Bloco não encontrado")
        try:
            _, pub = self._page(ws, block.page_id)
        except NotFoundError as exc:
            raise NotFoundError("Bloco não encontrado") from exc
        return block, pub
