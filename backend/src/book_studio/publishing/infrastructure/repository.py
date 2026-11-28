from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from book_studio.publishing.domain.model import (
    Block,
    Page,
    Publication,
    PublicationStatus,
    Section,
    SectionRole,
)
from book_studio.publishing.infrastructure.orm import BlockRow, PageRow, PublicationRow, SectionRow
from book_studio.shared.ids import WorkspaceId


def _publication(r: PublicationRow) -> Publication:
    return Publication(
        id=r.id,
        workspace_id=WorkspaceId(r.workspace_id),
        kind=r.kind,
        title=r.title,
        language=r.language,
        status=PublicationStatus(r.status),
        current_stage=r.current_stage,
        briefing=r.briefing,
        settings=dict(r.settings),
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


def _section(r: SectionRow) -> Section:
    return Section(r.id, r.publication_id, r.kind, SectionRole(r.role), r.title, r.position)


def _page(r: PageRow) -> Page:
    return Page(r.id, r.section_id, r.position, r.template, dict(r.data))


def _block(r: BlockRow) -> Block:
    return Block(r.id, r.page_id, r.type, r.position, dict(r.data), r.asset_id, r.revision_id)


class SqlPublicationRepository:
    def __init__(self, session: Session) -> None:
        self._s = session

    # publications -----------------------------------------------------------
    def add(self, p: Publication) -> None:
        self._s.add(
            PublicationRow(
                id=p.id,
                workspace_id=p.workspace_id,
                kind=p.kind,
                title=p.title,
                language=p.language,
                status=p.status.value,
                current_stage=p.current_stage,
                briefing=p.briefing,
                settings=p.settings,
                created_at=p.created_at,
                updated_at=p.updated_at,
            )
        )

    def get(self, workspace_id: WorkspaceId, publication_id: str) -> Publication | None:
        row = self._s.get(PublicationRow, publication_id)
        return _publication(row) if row is not None and row.workspace_id == workspace_id else None

    def list_for_workspace(self, workspace_id: WorkspaceId) -> list[Publication]:
        rows = self._s.scalars(
            select(PublicationRow)
            .where(PublicationRow.workspace_id == workspace_id)
            .order_by(PublicationRow.updated_at.desc())
        )
        return [_publication(r) for r in rows]

    def update(self, p: Publication) -> None:
        row = self._s.get_one(PublicationRow, p.id)
        row.kind = p.kind
        row.title = p.title
        row.language = p.language
        row.status = p.status.value
        row.current_stage = p.current_stage
        row.briefing = p.briefing
        row.settings = p.settings
        row.updated_at = p.updated_at

    def delete(self, publication_id: str) -> None:
        # Explicit, child-first deletes: correct even if a connection lacks foreign_keys=ON.
        section_ids = select(SectionRow.id).where(SectionRow.publication_id == publication_id)
        page_ids = select(PageRow.id).where(PageRow.section_id.in_(section_ids))
        self._s.execute(delete(BlockRow).where(BlockRow.page_id.in_(page_ids)))
        self._s.execute(delete(PageRow).where(PageRow.section_id.in_(section_ids)))
        self._s.execute(delete(SectionRow).where(SectionRow.publication_id == publication_id))
        self._s.execute(delete(PublicationRow).where(PublicationRow.id == publication_id))

    def page_counts(self, publication_ids: list[str]) -> dict[str, int]:
        if not publication_ids:
            return {}
        rows = self._s.execute(
            select(SectionRow.publication_id, func.count(PageRow.id))
            .join(PageRow, PageRow.section_id == SectionRow.id)
            .where(SectionRow.publication_id.in_(publication_ids))
            .group_by(SectionRow.publication_id)
        )
        return {pid: int(n) for pid, n in rows}

    def thumbnails(self, publication_ids: list[str]) -> dict[str, str]:
        """One revision per publication for the library card: the cover, else the first page."""
        if not publication_ids:
            return {}
        rows = self._s.execute(
            select(
                SectionRow.publication_id,
                SectionRow.role,
                SectionRow.position,
                PageRow.position,
                BlockRow.revision_id,
            )
            .join(PageRow, PageRow.section_id == SectionRow.id)
            .join(BlockRow, BlockRow.page_id == PageRow.id)
            .where(
                SectionRow.publication_id.in_(publication_ids), BlockRow.revision_id.is_not(None)
            )
        )
        best: dict[str, tuple[tuple[int, int, int], str]] = {}
        for pub_id, role, s_pos, p_pos, revision in rows:
            rank = (0 if role == SectionRole.COVER.value else 1, s_pos, p_pos)
            if revision and (pub_id not in best or rank < best[pub_id][0]):
                best[pub_id] = (rank, revision)
        return {pub_id: revision for pub_id, (_, revision) in best.items()}

    # sections ---------------------------------------------------------------
    def add_section(self, s: Section) -> None:
        self._s.add(
            SectionRow(
                id=s.id,
                publication_id=s.publication_id,
                kind=s.kind,
                role=s.role.value,
                title=s.title,
                position=s.position,
            )
        )

    def get_section(self, section_id: str) -> Section | None:
        row = self._s.get(SectionRow, section_id)
        return _section(row) if row is not None else None

    def list_sections(self, publication_id: str) -> list[Section]:
        rows = self._s.scalars(
            select(SectionRow)
            .where(SectionRow.publication_id == publication_id)
            .order_by(SectionRow.position)
        )
        return [_section(r) for r in rows]

    def delete_section(self, section_id: str) -> None:
        page_ids = select(PageRow.id).where(PageRow.section_id == section_id)
        self._s.execute(delete(BlockRow).where(BlockRow.page_id.in_(page_ids)))
        self._s.execute(delete(PageRow).where(PageRow.section_id == section_id))
        self._s.execute(delete(SectionRow).where(SectionRow.id == section_id))

    # pages ------------------------------------------------------------------
    def add_page(self, p: Page) -> None:
        self._s.add(
            PageRow(
                id=p.id,
                section_id=p.section_id,
                position=p.position,
                template=p.template,
                data=p.data,
            )
        )

    def get_page(self, page_id: str) -> Page | None:
        row = self._s.get(PageRow, page_id)
        return _page(row) if row is not None else None

    def list_pages(self, section_ids: list[str]) -> list[Page]:
        if not section_ids:
            return []
        rows = self._s.scalars(
            select(PageRow).where(PageRow.section_id.in_(section_ids)).order_by(PageRow.position)
        )
        return [_page(r) for r in rows]

    def update_page(self, p: Page) -> None:
        row = self._s.get_one(PageRow, p.id)
        row.template = p.template
        row.data = p.data
        row.position = p.position

    def delete_page(self, page_id: str) -> None:
        self._s.execute(delete(BlockRow).where(BlockRow.page_id == page_id))
        self._s.execute(delete(PageRow).where(PageRow.id == page_id))

    # blocks -----------------------------------------------------------------
    def add_block(self, b: Block) -> None:
        self._s.add(
            BlockRow(
                id=b.id,
                page_id=b.page_id,
                type=b.type,
                position=b.position,
                data=b.data,
                asset_id=b.asset_id,
                revision_id=b.revision_id,
            )
        )

    def get_block(self, block_id: str) -> Block | None:
        row = self._s.get(BlockRow, block_id)
        return _block(row) if row is not None else None

    def list_blocks(self, page_ids: list[str]) -> list[Block]:
        if not page_ids:
            return []
        rows = self._s.scalars(
            select(BlockRow).where(BlockRow.page_id.in_(page_ids)).order_by(BlockRow.position)
        )
        return [_block(r) for r in rows]

    def update_block(self, b: Block) -> None:
        row = self._s.get_one(BlockRow, b.id)
        row.data = b.data
        row.asset_id = b.asset_id
        row.revision_id = b.revision_id

    def delete_block(self, block_id: str) -> None:
        self._s.execute(delete(BlockRow).where(BlockRow.id == block_id))

    # positions --------------------------------------------------------------
    def next_section_position(self, publication_id: str) -> int:
        return self._next(
            select(func.max(SectionRow.position)).where(SectionRow.publication_id == publication_id)
        )

    def next_page_position(self, section_id: str) -> int:
        return self._next(
            select(func.max(PageRow.position)).where(PageRow.section_id == section_id)
        )

    def next_block_position(self, page_id: str) -> int:
        return self._next(select(func.max(BlockRow.position)).where(BlockRow.page_id == page_id))

    def _next(self, query: object) -> int:
        current = self._s.scalar(query)  # type: ignore[call-overload]
        return 0 if current is None else int(current) + 1
