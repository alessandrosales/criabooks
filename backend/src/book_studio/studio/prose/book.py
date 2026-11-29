"""Prose book state and storage adapter (chapters + optional figures)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService, MediaType
from book_studio.bootstrap import Runtime
from book_studio.identity.application.service import Character, IdentityProfile, IdentityService
from book_studio.kinds.plugins.prose_book.kind import ProseBookBriefing, ProseBookSettings
from book_studio.publishing.application.service import (
    Block,
    Page,
    PublicationService,
    SectionRole,
)
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import GeneratorSource, Provenance
from book_studio.studio.ai import AiChoice, ai_choice
from book_studio.studio.guide import GuideBible, read_bible
from book_studio.studio.print_export import (
    CoverState,
    ensure_cover_state,
    save_cover_state,
    set_cover_art_block,
)

FIGURE_BLOCK = "figure"
# Text-first Kinds composed by this studio, each with its own guidelines and unit.
PROSE_KINDS = frozenset({"prose_book", "workbook", "gamebook", "tutorial", "magazine"})
UNIT_LABEL = {
    "prose_book": "capítulos",
    "workbook": "lições",
    "gamebook": "seções",
    "tutorial": "capítulos",
    "magazine": "matérias",
}
KIND_LABEL = {
    "prose_book": "Livro em prosa",
    "workbook": "Apostila / workbook",
    "gamebook": "Livro-jogo / escape",
    "tutorial": "Tutorial / guia prático",
    "magazine": "Revista",
}


@dataclass
class ChapterState:
    id: str
    index: int
    title: str = ""
    summary: str = ""
    body: str = ""
    figure_caption: str = ""
    figure_alt: str = ""
    status: str = "pending"
    updated_at: datetime | None = None
    figure_block_id: str | None = None
    figure_revision_id: str | None = None
    review: dict[str, Any] | None = None

    @property
    def word_count(self) -> int:
        return len(self.body.split()) if self.body.strip() else 0

    def data(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "summary": self.summary,
            "body": self.body,
            "figure_caption": self.figure_caption,
            "figure_alt": self.figure_alt,
            "status": self.status,
            "review": self.review,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_page(cls, page: Page, index: int, blocks: list[Block]) -> ChapterState:
        d = page.data
        fig = next((b for b in blocks if b.type == FIGURE_BLOCK), None)
        return cls(
            id=page.id,
            index=index,
            title=str(d.get("title", "")),
            summary=str(d.get("summary", "")),
            body=str(d.get("body", "")),
            figure_caption=str(d.get("figure_caption", "")),
            figure_alt=str(d.get("figure_alt", "")),
            status=str(d.get("status", "pending")),
            updated_at=datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None,
            figure_block_id=fig.id if fig else None,
            figure_revision_id=fig.revision_id if fig else None,
            review=d.get("review") if isinstance(d.get("review"), dict) else None,
        )


@dataclass
class ProseBook:
    ws: WorkspaceId
    id: str
    kind: str
    title: str
    language: str
    briefing: ProseBookBriefing | None
    settings: ProseBookSettings
    settings_raw: dict[str, Any]
    chapters: list[ChapterState]
    body_section_id: str
    identity: IdentityProfile
    cover: CoverState
    ai: AiChoice = field(default_factory=AiChoice)

    @property
    def bible(self) -> GuideBible | None:
        return read_bible(self.identity)

    @property
    def synopsis(self) -> str:
        bible = self.bible
        if bible is not None:
            text = bible.summary.strip() or bible.logline.strip()
            if text:
                return text
        if self.briefing is not None and self.briefing.premise.strip():
            return self.briefing.premise.strip()
        return ""

    @property
    def unit_label(self) -> str:
        return UNIT_LABEL.get(self.kind, "capítulos")

    @property
    def with_cast(self) -> bool:
        """Fiction and biographies have a cast; essays, manuals and poetry do not."""
        genre = self.briefing.genre.value if self.briefing else "fiction"
        return genre in {"fiction", "biography"}

    @property
    def avoid(self) -> str:
        return self.briefing.avoid if self.briefing else ""

    def chapter(self, chapter_id: str) -> ChapterState:
        for ch in self.chapters:
            if ch.id == chapter_id:
                return ch
        raise NotFoundError(f"capítulo '{chapter_id}' não encontrado")


@dataclass
class Services:
    session: Session
    publications: PublicationService
    assets: AssetService
    identity: IdentityService


class ProseStore:
    def __init__(self, runtime: Runtime, workspace_id: WorkspaceId, publication_id: str) -> None:
        self.runtime = runtime
        self.ws = workspace_id
        self.publication_id = publication_id

    @contextmanager
    def services(self) -> Iterator[Services]:
        with self.runtime.db.session() as session:
            yield Services(
                session=session,
                publications=self.runtime.publication_service(session),
                assets=self.runtime.asset_service(session),
                identity=self.runtime.identity_service(session),
            )

    def load(self) -> ProseBook:
        with self.services() as sv:
            tree = sv.publications.tree(self.ws, self.publication_id)
            pub = tree.publication
            if pub.kind not in PROSE_KINDS:
                raise InvalidInputError(f"'{pub.kind}' não é um livro convencional")
            body = sv.publications.ensure_section(
                self.ws, self.publication_id, SectionRole.BODY, "Capítulos"
            ).id
            tree = sv.publications.tree(self.ws, self.publication_id)
            identity = sv.identity.get(self.ws, self.publication_id)
            ai = ai_choice(self.runtime, sv.session)
            cover = ensure_cover_state(sv.publications, self.ws, self.publication_id, tree)

        chapters: list[ChapterState] = []
        for st in tree.sections:
            if st.section.id == body:
                chapters = [
                    ChapterState.from_page(pt.page, i, pt.blocks)
                    for i, pt in enumerate(st.pages, start=1)
                ]

        return ProseBook(
            ws=self.ws,
            id=pub.id,
            kind=pub.kind,
            title=pub.title,
            language=pub.language,
            briefing=ProseBookBriefing.model_validate(pub.briefing) if pub.briefing else None,
            settings=ProseBookSettings.model_validate(pub.settings),
            settings_raw=dict(pub.settings),
            chapters=chapters,
            body_section_id=body,
            identity=identity,
            cover=cover,
            ai=ai,
        )

    def save_cover(self, cover: CoverState) -> None:
        with self.services() as sv:
            save_cover_state(sv.publications, self.ws, cover)

    def set_cover_art(self, cover: CoverState, revision_id: str) -> None:
        with self.services() as sv:
            set_cover_art_block(sv.publications, self.ws, cover, revision_id)

    def put_png(
        self, png_bytes: bytes, name: str, prov: Provenance, asset_id: str | None = None
    ) -> str:
        with self.services() as sv:
            if asset_id is None:
                asset_id = sv.assets.create_asset(
                    self.ws, MediaType.IMAGE, name, self.publication_id
                ).id
            rev = sv.assets.add_revision(self.ws, asset_id, png_bytes, "image/png", prov)
            sv.session.commit()
        return rev.id

    def asset_of(self, revision_id: str) -> str:
        with self.services() as sv:
            return sv.assets.get_revision(self.ws, revision_id).asset_id

    def save_chapter(self, ch: ChapterState) -> None:
        with self.services() as sv:
            sv.publications.update_page(self.ws, ch.id, data=ch.data())

    def replace_chapters(self, book: ProseBook, chapters: list[ChapterState]) -> list[ChapterState]:
        with self.services() as sv:
            created = sv.publications.replace_pages(
                self.ws, book.body_section_id, [c.data() for c in chapters], template="chapter"
            )
        for state, p in zip(chapters, created, strict=True):
            state.id = p.id
            state.figure_block_id = state.figure_revision_id = None
        book.chapters = chapters
        return chapters

    def add_chapter(self, book: ProseBook, state: ChapterState) -> ChapterState:
        with self.services() as sv:
            p = sv.publications.add_page(
                self.ws, book.body_section_id, template="chapter", data=state.data()
            )
        state.id = p.id
        book.chapters.append(state)
        return state

    def delete_chapter(self, chapter_id: str) -> None:
        with self.services() as sv:
            sv.publications.delete_page(self.ws, chapter_id)

    def save_bible(self, bible: GuideBible | None) -> None:
        with self.services() as sv:
            sv.identity.set_bible(
                self.ws, self.publication_id, bible.model_dump() if bible is not None else None
            )

    def add_character(self, name: str, description: str) -> Character:
        with self.services() as sv:
            return sv.identity.add_character(self.ws, self.publication_id, name, description)

    def update_character_description(self, character_id: str, description: str) -> None:
        with self.services() as sv:
            char = sv.identity.get_character(self.ws, self.publication_id, character_id)
            sv.identity.update_character(
                self.ws, self.publication_id, replace(char, description=description.strip())
            )

    def delete_character(self, character_id: str) -> None:
        with self.services() as sv:
            sv.identity.remove_character(self.ws, self.publication_id, character_id)

    def put_document(self, data: bytes, name: str, content_type: str, prov: Provenance) -> str:
        with self.services() as sv:
            asset = sv.assets.create_asset(self.ws, MediaType.DOCUMENT, name, self.publication_id)
            rev = sv.assets.add_revision(self.ws, asset.id, data, content_type, prov)
            sv.session.commit()
        return rev.id

    def read(self, revision_id: str) -> bytes:
        with self.services() as sv:
            return sv.assets.read_revision(self.ws, revision_id)[0]


def prose_provenance(source: GeneratorSource, **extra: Any) -> Provenance:
    return Provenance(
        source=source,
        created_at=utcnow(),
        generator_version="prose-v2",
        extra=extra,
    )
