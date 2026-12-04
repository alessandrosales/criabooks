"""Comics publication state and storage adapter (``manga``, ``webtoon``, ``comic``)."""

from __future__ import annotations

import io
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from PIL import Image
from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService, MediaType
from book_studio.bootstrap import Runtime
from book_studio.identity.application.service import (
    Character,
    IdentityProfile,
    IdentityService,
    SheetStatus,
)
from book_studio.kinds.plugins._illustrated.identity import DetailLevel, parse_detail_level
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

COMIC_KINDS = frozenset({"manga", "webtoon", "comic", "picture_book"})
COMIC_ART_BLOCK = "comic_page"


@dataclass
class ComicPageState:
    """One comic/manga/webtoon page with panel breakdown, balloons, and composed PNG."""

    id: str
    index: int
    title: str = ""
    layout: str = "dramatic_4"
    panels: list[dict[str, Any]] = field(default_factory=list)
    status: str = "pending"
    error: str | None = None
    updated_at: datetime | None = None
    art_block_id: str | None = None
    art_revision_id: str | None = None
    review: dict[str, Any] | None = None

    def data(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "layout": self.layout,
            "panels": self.panels,
            "status": self.status,
            "error": self.error,
            "review": self.review,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    @classmethod
    def from_page(cls, page: Page, index: int, blocks: list[Block]) -> ComicPageState:
        d = page.data
        art = next((b for b in blocks if b.type == COMIC_ART_BLOCK), None)
        return cls(
            id=page.id,
            index=index,
            title=str(d.get("title", "")),
            layout=str(d.get("layout", "dramatic_4")),
            panels=list(d.get("panels") or []),
            status=str(d.get("status", "pending")),
            error=d.get("error"),
            updated_at=datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None,
            art_block_id=art.id if art else None,
            art_revision_id=art.revision_id if art else None,
            review=d.get("review") if isinstance(d.get("review"), dict) else None,
        )


@dataclass
class ComicBook:
    ws: WorkspaceId
    id: str
    kind: str
    title: str
    language: str
    briefing_raw: dict[str, Any] | None
    settings_raw: dict[str, Any]
    identity: IdentityProfile
    pages: list[ComicPageState]
    body_section_id: str
    cover: CoverState
    ai: AiChoice = field(default_factory=AiChoice)

    @property
    def synopsis(self) -> str:
        bible = self.bible
        if bible is not None:
            text = bible.summary.strip() or bible.logline.strip()
            if text:
                return text
        return self.theme.strip()

    @property
    def reading_direction(self) -> str:
        if self.kind == "manga":
            return "rtl"
        if self.kind == "webtoon":
            return "vertical"
        return "ltr"

    @property
    def screentone(self) -> bool:
        return self.kind == "manga" and bool(self.settings_raw.get("screentone", True))

    @property
    def theme(self) -> str:
        return str((self.briefing_raw or {}).get("theme", ""))

    @property
    def bible(self) -> GuideBible | None:
        return read_bible(self.identity)

    @property
    def world(self) -> str:
        """World rules from the story guide (older briefings still carry a ``world``)."""
        bible = self.bible
        if bible is not None and bible.world_rules:
            return "; ".join(r for r in bible.world_rules if r.strip())
        return str((self.briefing_raw or {}).get("world", ""))

    @property
    def avoid(self) -> str:
        return str((self.briefing_raw or {}).get("avoid", ""))

    @property
    def page_count(self) -> int:
        raw = (self.briefing_raw or {}).get("page_count")
        return int(raw) if isinstance(raw, int) else 8

    @property
    def style_prompt(self) -> str:
        return str(self.settings_raw.get("style_prompt", ""))

    @property
    def anchor_detail_level(self) -> DetailLevel:
        return parse_detail_level(self.identity.story.get("anchor_detail_level"), self.kind)

    @property
    def provider(self) -> str:
        """The workspace's AI provider (empty = automatic); never a per-book setting."""
        return self.ai.provider

    @property
    def model(self) -> str | None:
        return self.ai.model

    def page(self, page_id: str) -> ComicPageState:
        for p in self.pages:
            if p.id == page_id:
                return p
        raise NotFoundError(f"página '{page_id}' não encontrada")


@dataclass
class Services:
    session: Session
    publications: PublicationService
    identity: IdentityService
    assets: AssetService


class ComicStore:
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
                identity=self.runtime.identity_service(session),
                assets=self.runtime.asset_service(session),
            )

    def load(self) -> ComicBook:
        with self.services() as sv:
            tree = sv.publications.tree(self.ws, self.publication_id)
            pub = tree.publication
            if pub.kind not in COMIC_KINDS:
                raise InvalidInputError(f"'{pub.kind}' não é um tipo de quadrinho")
            body = sv.publications.ensure_section(
                self.ws, self.publication_id, SectionRole.BODY, "Páginas"
            ).id
            tree = sv.publications.tree(self.ws, self.publication_id)
            identity = sv.identity.get(self.ws, self.publication_id)
            ai = ai_choice(self.runtime, sv.session)
            cover = ensure_cover_state(sv.publications, self.ws, self.publication_id, tree)

        pages: list[ComicPageState] = []
        for st in tree.sections:
            if st.section.id == body:
                pages = [
                    ComicPageState.from_page(pt.page, i, pt.blocks)
                    for i, pt in enumerate(st.pages, start=1)
                ]

        return ComicBook(
            ws=self.ws,
            id=pub.id,
            kind=pub.kind,
            title=pub.title,
            language=pub.language,
            briefing_raw=dict(pub.briefing) if pub.briefing else None,
            settings_raw=dict(pub.settings),
            identity=identity,
            pages=pages,
            body_section_id=body,
            cover=cover,
            ai=ai,
        )

    def save_cover(self, cover: CoverState) -> None:
        with self.services() as sv:
            save_cover_state(sv.publications, self.ws, cover)

    def set_cover_art(self, cover: CoverState, revision_id: str) -> None:
        with self.services() as sv:
            set_cover_art_block(sv.publications, self.ws, cover, revision_id)

    def save_page(self, page: ComicPageState) -> None:
        with self.services() as sv:
            sv.publications.update_page(self.ws, page.id, data=page.data())

    def replace_pages(self, book: ComicBook, pages: list[ComicPageState]) -> list[ComicPageState]:
        with self.services() as sv:
            created = sv.publications.replace_pages(
                self.ws, book.body_section_id, [p.data() for p in pages], template="comic"
            )
        for state, p in zip(pages, created, strict=True):
            state.id = p.id
            state.art_block_id = state.art_revision_id = None
        book.pages = pages
        return pages

    def add_page(self, book: ComicBook, state: ComicPageState) -> ComicPageState:
        with self.services() as sv:
            p = sv.publications.add_page(
                self.ws, book.body_section_id, template="comic", data=state.data()
            )
        state.id = p.id
        book.pages.append(state)
        return state

    def delete_page(self, page_id: str) -> None:
        with self.services() as sv:
            sv.publications.delete_page(self.ws, page_id)

    def add_character(self, name: str, description: str) -> Character:
        with self.services() as sv:
            return sv.identity.add_character(self.ws, self.publication_id, name, description)

    def delete_character(self, character_id: str) -> None:
        with self.services() as sv:
            sv.identity.remove_character(self.ws, self.publication_id, character_id)

    def update_character(self, char: Character) -> None:
        with self.services() as sv:
            sv.identity.update_character(self.ws, self.publication_id, char)

    def save_bible(self, bible: GuideBible | None) -> None:
        with self.services() as sv:
            sv.identity.set_bible(
                self.ws, self.publication_id, bible.model_dump() if bible is not None else None
            )

    def set_anchor(self, revision_id: str | None) -> None:
        with self.services() as sv:
            sv.identity.set_anchor(self.ws, self.publication_id, revision_id)

    def save_story(self, **story: Any) -> None:
        with self.services() as sv:
            profile = sv.identity.get(self.ws, self.publication_id)
            merged = {**profile.story, **story}
            sv.identity.save(replace(profile, story=merged))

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

    def put_document(self, data: bytes, name: str, content_type: str, prov: Provenance) -> str:
        with self.services() as sv:
            asset = sv.assets.create_asset(self.ws, MediaType.DOCUMENT, name, self.publication_id)
            rev = sv.assets.add_revision(self.ws, asset.id, data, content_type, prov)
            sv.session.commit()
        return rev.id

    def read(self, revision_id: str) -> bytes:
        with self.services() as sv:
            return sv.assets.read_revision(self.ws, revision_id)[0]

    def read_image(self, revision_id: str) -> Image.Image:
        img = Image.open(io.BytesIO(self.read(revision_id)))
        img.load()
        return img

    def set_page_art(self, page: ComicPageState, revision_id: str) -> None:
        with self.services() as sv:
            if page.art_block_id is None:
                b = sv.publications.add_block(self.ws, page.id, COMIC_ART_BLOCK, {}, revision_id)
                page.art_block_id = b.id
            else:
                sv.publications.update_block(self.ws, page.art_block_id, revision_id=revision_id)
        page.art_revision_id = revision_id


# Written by the pipeline; the script editor does not send them back.
_INTERNAL_PANEL_FIELDS = ("qa", "error", "staging")


def keep_internal_fields(
    old: list[dict[str, Any]], new: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Edited panels plus the internal fields of the same panel (same place and art)."""
    out = [dict(p) for p in new]
    for before, after in zip(old, out, strict=False):
        if before.get("art_revision_id") == after.get("art_revision_id"):
            for key in _INTERNAL_PANEL_FIELDS:
                if key in before:
                    after.setdefault(key, before[key])
    return out


def comic_provenance(source: GeneratorSource, **extra: Any) -> Provenance:
    return Provenance(
        source=source,
        created_at=utcnow(),
        generator_version="comics-v2",
        extra=extra,
    )


def reset_sheet_status(char: Character, revision_id: str) -> Character:
    return Character(
        id=char.id,
        name=char.name,
        description=char.description,
        approved=char.approved,
        design=char.design,
        design_source=char.design_source,
        sheet_status=SheetStatus.READY,
        sheet_source=char.sheet_source,
        sheet_revision_id=revision_id,
        upload_revision_id=char.upload_revision_id,
        error=None,
        updated_at=utcnow(),
    )
