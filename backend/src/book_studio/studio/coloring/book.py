"""The coloring book as one object (the v2 equivalent of v1's ``SessionState``).

``Book`` is assembled from the publication (briefing, settings, pages), its identity
profile (bible, cast, anchor, story) and the chosen preset. The ported v1 pipeline reads
it with the same attribute names it used before. ``BookStore`` writes each change back
to the owning context through its application service, one short transaction per write,
so the worker never holds a database lock while a provider is drawing.
"""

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
from book_studio.kinds.plugins.coloring_book.brief import StoryBible, StoryBrief
from book_studio.kinds.plugins.coloring_book.identity import CharacterDesign, parse_design
from book_studio.kinds.plugins.coloring_book.kind import ColoringBookBriefing, ColoringBookSettings
from book_studio.kinds.plugins.coloring_book.presets import (
    StylePreset,
    builtin_presets,
    default_page_layout_for_category,
    get_preset,
)
from book_studio.production.application.spec import BookConfig, CaptionConfig, ProcessingConfig
from book_studio.publishing.application.service import (
    Block,
    Page,
    PublicationService,
    PublicationTree,
    SectionRole,
)
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.ids import WorkspaceId
from book_studio.shared.provenance import GeneratorSource, Provenance
from book_studio.studio.ai import AiChoice, ai_choice

ART_BLOCK = "art"
COVER_BLOCK = "cover_art"
DPI = 300


@dataclass
class PageState:
    """One interior page (v1 field names). Stored in ``Page.data`` + an ``art`` block."""

    id: str
    index: int
    prompt: str = ""
    title: str = ""
    caption_text: str = ""
    character_ids: list[str] = field(default_factory=list)
    beat: str = ""
    line_main_mm: float | None = None
    line_detail_mm: float | None = None
    tiny_regions: int | None = None
    line_fixed_px: int = 0
    status: str = "pending"
    error: str | None = None
    seed: int | None = None
    width_px: int | None = None
    height_px: int | None = None
    updated_at: datetime | None = None
    art_block_id: str | None = None
    art_revision_id: str | None = None
    raw_revision_id: str | None = None
    review: dict[str, Any] | None = None
    qa: dict[str, Any] | None = None  # automatic review of the current art

    _DATA_FIELDS = (
        "prompt",
        "title",
        "caption_text",
        "character_ids",
        "beat",
        "line_main_mm",
        "line_detail_mm",
        "tiny_regions",
        "line_fixed_px",
        "status",
        "error",
        "seed",
        "width_px",
        "height_px",
        "review",
        "qa",
    )

    def data(self) -> dict[str, Any]:
        out = {k: getattr(self, k) for k in self._DATA_FIELDS}
        out["updated_at"] = self.updated_at.isoformat() if self.updated_at else None
        return out

    @classmethod
    def from_page(cls, page: Page, index: int, blocks: list[Block]) -> PageState:
        d = page.data
        art = next((b for b in blocks if b.type == ART_BLOCK), None)
        state = cls(id=page.id, index=index)
        for key in cls._DATA_FIELDS:
            if key in d:
                setattr(state, key, d[key])
        state.character_ids = list(d.get("character_ids") or [])
        state.updated_at = datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None
        if art is not None:
            state.art_block_id = art.id
            state.art_revision_id = art.revision_id
            state.raw_revision_id = art.data.get("raw_revision_id")
        return state


@dataclass
class BookCharacter:
    """A cast member (v1 field names) backed by ``identity.Character``."""

    id: str
    name: str
    description: str = ""
    approved: bool = False
    design: CharacterDesign | None = None
    design_source: str = ""
    sheet_status: str = "empty"
    sheet_source: str = ""
    sheet_revision_id: str | None = None
    upload_revision_id: str | None = None
    error: str | None = None
    updated_at: datetime | None = None

    @classmethod
    def of(cls, c: Character) -> BookCharacter:
        return cls(
            id=c.id,
            name=c.name,
            description=c.description,
            approved=c.approved,
            design=parse_design(c.design) if c.design else None,
            design_source=c.design_source,
            sheet_status=c.sheet_status.value,
            sheet_source=c.sheet_source,
            sheet_revision_id=c.sheet_revision_id,
            upload_revision_id=c.upload_revision_id,
            error=c.error,
            updated_at=c.updated_at,
        )

    def to_identity(self) -> Character:
        return Character(
            id=self.id,
            name=self.name,
            description=self.description,
            approved=self.approved,
            design=self.design.model_dump() if self.design else None,
            design_source=self.design_source,
            sheet_status=SheetStatus(self.sheet_status),
            sheet_source=self.sheet_source,
            sheet_revision_id=self.sheet_revision_id,
            upload_revision_id=self.upload_revision_id,
            error=self.error,
            updated_at=self.updated_at,
        )


@dataclass
class CoverState:
    page_id: str
    title: str = ""
    prompt: str = ""
    status: str = "pending"
    error: str | None = None
    updated_at: datetime | None = None
    block_id: str | None = None
    revision_id: str | None = None

    def data(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "prompt": self.prompt,
            "status": self.status,
            "error": self.error,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class Book:
    ws: WorkspaceId
    id: str
    title: str
    language: str
    briefing: ColoringBookBriefing | None
    settings: ColoringBookSettings
    identity: IdentityProfile
    pages: list[PageState]
    characters: list[BookCharacter]
    cover: CoverState
    body_section_id: str
    ai: AiChoice = field(default_factory=AiChoice)

    # -- v1 SessionState vocabulary ------------------------------------------------
    @property
    def category(self) -> str:
        """The chosen style (preset) defines the category; the briefing no longer asks for it."""
        chosen = get_preset(self.settings.preset_id.value) if self.settings.preset_id else None
        if chosen is not None:
            return chosen.category
        return self.briefing.category.value if self.briefing else "kids"

    @property
    def preset(self) -> StylePreset:
        chosen = get_preset(self.settings.preset_id.value) if self.settings.preset_id else None
        if chosen is not None:
            return chosen
        same_category = [p for p in builtin_presets() if p.category == self.category]
        return (same_category or builtin_presets())[0]

    @property
    def preset_id(self) -> str:
        return self.preset.id

    @property
    def context_prompt(self) -> str:
        return self.settings.style_prompt.strip() or self.preset.context_prompt

    @property
    def negative_prompt(self) -> str:
        return self.settings.negative_prompt.strip() or self.preset.negative_prompt

    @property
    def processing(self) -> ProcessingConfig:
        return self.preset.processing

    @property
    def page_layout(self) -> str:
        if self.settings.page_layout is not None:
            return self.settings.page_layout.value
        return default_page_layout_for_category(self.category)

    @property
    def anchor_detail_level(self) -> DetailLevel:
        return parse_detail_level(self.identity.story.get("anchor_detail_level"), self.category)

    @property
    def caption_enabled(self) -> bool:
        return self.settings.caption_enabled

    @property
    def caption_position(self) -> str:
        return self.settings.caption_position.value

    @property
    def caption_font_family(self) -> str:
        return self.settings.caption_font_family.value

    @property
    def caption_font_bold(self) -> bool:
        return self.settings.caption_font_bold

    @property
    def story_brief(self) -> StoryBrief:
        b = self.briefing
        if b is None:
            return StoryBrief()
        # Tone, moral, world and cast belong to the story guide (bible), not the briefing.
        return StoryBrief(age_band=b.age_band.value, logline=b.theme, avoid=b.avoid)

    @property
    def story_bible(self) -> StoryBible | None:
        return StoryBible.model_validate(self.identity.bible) if self.identity.bible else None

    @property
    def story_premise(self) -> str:
        return str(self.identity.story.get("premise", ""))

    @property
    def story_synopsis(self) -> str:
        return str(self.identity.story.get("synopsis", ""))

    @property
    def story_mode(self) -> str:
        return self.briefing.story_mode.value if self.briefing else "narrative"

    @property
    def author(self) -> str:
        return self.settings.author

    def caption_config(self) -> CaptionConfig:
        s = self.settings
        return CaptionConfig(
            enabled=s.caption_enabled,
            style=s.caption_style.value,
            position=s.caption_position.value,
            font_family=s.caption_font_family.value,
            bold=s.caption_font_bold,
            font_size_ratio=s.caption_font_size,
        )

    def config(self) -> BookConfig:
        s = self.settings
        return BookConfig(
            title=self.title,
            author=s.author,
            language=self.language,
            page_size=s.page_size.value,
            # As in v1's book.yaml: interior pages at trim size; profiles handle margins.
            bleed_in=0,
            dpi=DPI,
            theme=self.briefing.theme if self.briefing else "",
            negative_prompt=self.negative_prompt,
            pages=max(1, len(self.pages)),
            include_title_page=s.include_title_page,
            include_belongs_to_page=s.include_belongs_to_page,
            include_color_test_page=s.include_color_test_page,
            blank_verso=s.blank_verso,
            processing=self.processing,
            caption=self.caption_config(),
        )

    def page(self, page_id: str) -> PageState:
        for p in self.pages:
            if p.id == page_id:
                return p
        raise NotFoundError("Página não encontrada neste livro")

    def character(self, character_id: str) -> BookCharacter:
        for c in self.characters:
            if c.id == character_id:
                return c
        raise NotFoundError("Personagem não encontrado neste livro")


@dataclass
class Services:
    session: Session
    publications: PublicationService
    identity: IdentityService
    assets: AssetService


class BookStore:
    """Loads and saves a ``Book``. Each method is one short transaction."""

    def __init__(self, runtime: Runtime, ws: WorkspaceId, publication_id: str) -> None:
        self.runtime = runtime
        self.ws = ws
        self.publication_id = publication_id

    @contextmanager
    def services(self) -> Iterator[Services]:
        with self.runtime.db.session() as s:
            yield Services(
                s,
                self.runtime.publication_service(s),
                self.runtime.identity_service(s),
                self.runtime.asset_service(s),
            )

    # -- load ----------------------------------------------------------------------
    def load(self) -> Book:
        with self.services() as sv:
            tree = sv.publications.tree(self.ws, self.publication_id)
            if tree.publication.kind != "coloring_book":
                raise InvalidInputError("Esta publicação não é um livro de colorir")
            body = self._section(sv, tree, SectionRole.BODY, "Miolo")
            cover_section = self._section(sv, tree, SectionRole.COVER, "Capa")
            tree = sv.publications.tree(self.ws, self.publication_id)
            identity = sv.identity.get(self.ws, self.publication_id)
            ai = ai_choice(self.runtime, sv.session)
        pub = tree.publication
        pages: list[PageState] = []
        cover: CoverState | None = None
        for st in tree.sections:
            if st.section.id == body:
                pages = [
                    PageState.from_page(pt.page, i, pt.blocks)
                    for i, pt in enumerate(st.pages, start=1)
                ]
            elif st.section.id == cover_section:
                cover = (
                    self._cover_state(st.pages[0].page, st.pages[0].blocks) if st.pages else None
                )
        if cover is None:
            with self.services() as sv:
                page = sv.publications.add_page(self.ws, cover_section, "cover")
            cover = CoverState(page_id=page.id)
        return Book(
            ws=self.ws,
            id=pub.id,
            title=pub.title,
            language=pub.language,
            briefing=ColoringBookBriefing.model_validate(pub.briefing) if pub.briefing else None,
            settings=ColoringBookSettings.model_validate(pub.settings),
            identity=identity,
            pages=pages,
            characters=[BookCharacter.of(c) for c in identity.characters],
            cover=cover,
            body_section_id=body,
            ai=ai,
        )

    def _section(self, sv: Services, tree: PublicationTree, role: SectionRole, title: str) -> str:
        for st in tree.sections:
            if st.section.role is role:
                return st.section.id
        return sv.publications.ensure_section(self.ws, self.publication_id, role, title).id

    @staticmethod
    def _cover_state(page: Page, blocks: list[Block]) -> CoverState:
        d = page.data
        block = next((b for b in blocks if b.type == COVER_BLOCK), None)
        return CoverState(
            page_id=page.id,
            title=d.get("title", ""),
            prompt=d.get("prompt", ""),
            status=d.get("status", "pending"),
            error=d.get("error"),
            updated_at=datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None,
            block_id=block.id if block else None,
            revision_id=block.revision_id if block else None,
        )

    # -- save ----------------------------------------------------------------------
    def save_page(self, page: PageState) -> None:
        with self.services() as sv:
            sv.publications.update_page(self.ws, page.id, data=page.data())

    def save_cover(self, cover: CoverState) -> None:
        with self.services() as sv:
            sv.publications.update_page(self.ws, cover.page_id, data=cover.data())

    def replace_pages(self, book: Book, pages: list[PageState]) -> None:
        with self.services() as sv:
            created = sv.publications.replace_pages(
                self.ws, book.body_section_id, [p.data() for p in pages], template="illustration"
            )
        for state, page in zip(pages, created, strict=True):
            state.id = page.id
            state.art_block_id = state.art_revision_id = state.raw_revision_id = None
        book.pages = pages

    def save_character(self, character: BookCharacter) -> None:
        with self.services() as sv:
            sv.identity.update_character(self.ws, self.publication_id, character.to_identity())

    def save_cast(self, book: Book) -> None:
        with self.services() as sv:
            profile = sv.identity.get(self.ws, self.publication_id)
            profile = replace(profile, characters=tuple(c.to_identity() for c in book.characters))
            book.identity = sv.identity.save(profile)

    def save_story(self, book: Book, **story: Any) -> None:
        with self.services() as sv:
            profile = sv.identity.get(self.ws, self.publication_id)
            merged = {**profile.story, **story}
            book.identity = sv.identity.save(replace(profile, story=merged))

    def save_bible(self, book: Book, bible: StoryBible | None) -> None:
        with self.services() as sv:
            book.identity = sv.identity.set_bible(
                self.ws, self.publication_id, bible.model_dump(mode="json") if bible else None
            )

    def save_settings(self, book: Book, **changes: Any) -> None:
        """Writes some settings back (validated like an edit in the settings form)."""
        data = {**book.settings.model_dump(mode="json"), **changes}
        with self.services() as sv:
            pub = sv.publications.set_settings(self.ws, self.publication_id, data)
        book.settings = ColoringBookSettings.model_validate(pub.settings)

    def set_title(self, book: Book, title: str) -> None:
        title = title.strip()[:200]
        if not title:
            return
        with self.services() as sv:
            sv.publications.update(self.ws, self.publication_id, title=title)
        book.title = title

    def set_anchor(self, book: Book, revision_id: str | None) -> None:
        with self.services() as sv:
            book.identity = sv.identity.set_anchor(self.ws, self.publication_id, revision_id)

    # -- images ----------------------------------------------------------------------
    def put_png(
        self,
        image: Image.Image,
        name: str,
        provenance: Provenance,
        asset_id: str | None = None,
    ) -> tuple[str, str]:
        """Stores ``image`` as a new revision (creating the asset). Returns (asset, revision)."""
        buf = io.BytesIO()
        image.save(buf, "PNG", dpi=(DPI, DPI))
        with self.services() as sv:
            if asset_id is None:
                asset_id = sv.assets.create_asset(
                    self.ws, MediaType.IMAGE, name, self.publication_id
                ).id
            revision = sv.assets.add_revision(
                self.ws, asset_id, buf.getvalue(), "image/png", provenance
            )
            sv.session.commit()
        return asset_id, revision.id

    def put_file(self, data: bytes, name: str, content_type: str, provenance: Provenance) -> str:
        with self.services() as sv:
            asset = sv.assets.create_asset(self.ws, MediaType.DOCUMENT, name, self.publication_id)
            revision = sv.assets.add_revision(self.ws, asset.id, data, content_type, provenance)
            sv.session.commit()
        return revision.id

    def read(self, revision_id: str) -> bytes:
        with self.services() as sv:
            return sv.assets.read_revision(self.ws, revision_id)[0]

    def read_image(self, revision_id: str) -> Image.Image:
        img = Image.open(io.BytesIO(self.read(revision_id)))
        img.load()
        return img

    def asset_of(self, revision_id: str) -> str:
        with self.services() as sv:
            return sv.assets.get_revision(self.ws, revision_id).asset_id

    def set_page_art(self, page: PageState, revision_id: str, raw_revision_id: str | None) -> None:
        """Points the page's ``art`` block at a new revision (creating the block once)."""
        data = {"raw_revision_id": raw_revision_id}
        with self.services() as sv:
            if page.art_block_id is None:
                block = sv.publications.add_block(self.ws, page.id, ART_BLOCK, data, revision_id)
                page.art_block_id = block.id
            else:
                sv.publications.update_block(
                    self.ws, page.art_block_id, data=data, revision_id=revision_id
                )
        page.art_revision_id = revision_id
        page.raw_revision_id = raw_revision_id

    def set_cover_art(self, cover: CoverState, revision_id: str) -> None:
        with self.services() as sv:
            if cover.block_id is None:
                block = sv.publications.add_block(
                    self.ws, cover.page_id, COVER_BLOCK, {}, revision_id
                )
                cover.block_id = block.id
            else:
                sv.publications.update_block(self.ws, cover.block_id, revision_id=revision_id)
        cover.revision_id = revision_id


def provenance(
    source: GeneratorSource,
    *,
    provider: str | None = None,
    model: str | None = None,
    seed: int | None = None,
    **extra: Any,
) -> Provenance:
    return Provenance(
        source=source,
        created_at=utcnow(),
        provider=provider,
        model=model,
        seed=seed,
        generator_version="coloring-v1-port",
        extra=extra,
    )
