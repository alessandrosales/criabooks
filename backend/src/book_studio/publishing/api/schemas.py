"""HTTP schemas of the publishing context."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from book_studio.publishing.application.service import (
    Block,
    Page,
    Publication,
    PublicationStatus,
    PublicationSummary,
    PublicationTree,
    Section,
    SectionRole,
)


class PublicationOut(BaseModel):
    id: str
    kind: str
    title: str
    language: str
    status: PublicationStatus
    current_stage: str
    briefing: dict[str, Any] | None
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, p: Publication) -> "PublicationOut":
        return cls(
            id=p.id,
            kind=p.kind,
            title=p.title,
            language=p.language,
            status=p.status,
            current_stage=p.current_stage,
            briefing=p.briefing,
            settings=p.settings,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )


class PublicationSummaryOut(PublicationOut):
    page_count: int
    thumbnail_revision_id: str | None

    @classmethod
    def of_summary(cls, s: PublicationSummary) -> "PublicationSummaryOut":
        return cls(
            **PublicationOut.of(s.publication).model_dump(),
            page_count=s.page_count,
            thumbnail_revision_id=s.thumbnail_revision_id,
        )


class BlockOut(BaseModel):
    id: str
    page_id: str
    type: str
    position: int
    data: dict[str, Any]
    asset_id: str | None
    revision_id: str | None

    @classmethod
    def of(cls, b: Block) -> "BlockOut":
        return cls(
            id=b.id,
            page_id=b.page_id,
            type=b.type,
            position=b.position,
            data=b.data,
            asset_id=b.asset_id,
            revision_id=b.revision_id,
        )


class PageOut(BaseModel):
    id: str
    section_id: str
    position: int
    template: str | None
    data: dict[str, Any]
    blocks: list[BlockOut] = []

    @classmethod
    def of(cls, p: Page, blocks: list[Block] | None = None) -> "PageOut":
        return cls(
            id=p.id,
            section_id=p.section_id,
            position=p.position,
            template=p.template,
            data=p.data,
            blocks=[BlockOut.of(b) for b in blocks or []],
        )


class SectionOut(BaseModel):
    id: str
    publication_id: str
    kind: str
    role: SectionRole
    title: str
    position: int
    pages: list[PageOut] = []

    @classmethod
    def of(cls, s: Section, pages: list[PageOut] | None = None) -> "SectionOut":
        return cls(
            id=s.id,
            publication_id=s.publication_id,
            kind=s.kind,
            role=s.role,
            title=s.title,
            position=s.position,
            pages=pages or [],
        )


class PublicationTreeOut(PublicationOut):
    sections: list[SectionOut]
    # Why the Kind can no longer be changed (None = the book is still empty).
    kind_locked_reason: str | None = None

    @classmethod
    def of_tree(cls, t: PublicationTree) -> "PublicationTreeOut":
        sections = [
            SectionOut.of(st.section, [PageOut.of(pt.page, pt.blocks) for pt in st.pages])
            for st in t.sections
        ]
        return cls(**PublicationOut.of(t.publication).model_dump(), sections=sections)


class CreatePublicationIn(BaseModel):
    kind: str = Field(min_length=1, max_length=50)
    title: str = Field(min_length=1, max_length=200)
    language: str = Field(default="pt-BR", max_length=10)
    briefing: dict[str, Any] | None = None


class ChangeKindIn(BaseModel):
    kind: str = Field(min_length=1, max_length=50)


class UpdatePublicationIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    language: str | None = Field(default=None, max_length=10)
    status: PublicationStatus | None = None


class DocumentIn(BaseModel):
    """Briefing or settings document, validated by the publication's Kind."""

    data: dict[str, Any]


class StageIn(BaseModel):
    stage: str = Field(min_length=1, max_length=20)


class CreateSectionIn(BaseModel):
    role: SectionRole = SectionRole.BODY
    title: str = Field(min_length=1, max_length=200)
    kind: str | None = Field(default=None, max_length=50)


class CreatePageIn(BaseModel):
    template: str | None = Field(default=None, max_length=100)
    data: dict[str, Any] = Field(default_factory=dict)


class CreateBlockIn(BaseModel):
    type: str = Field(min_length=2, max_length=50)
    data: dict[str, Any] = Field(default_factory=dict)
    revision_id: str | None = None


class UpdateBlockIn(BaseModel):
    data: dict[str, Any] | None = None
    revision_id: str | None = None
