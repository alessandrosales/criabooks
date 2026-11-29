"""Puzzle & activity publication state and storage adapter (Fases 3 & 4, ADR-0020)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from book_studio.assets.application.service import AssetService, MediaType
from book_studio.bootstrap import Runtime
from book_studio.identity.application.service import IdentityProfile, IdentityService
from book_studio.kinds.plugins.crossword.kind import CrosswordBriefing, CrosswordSettings
from book_studio.kinds.plugins.cryptogram.kind import CryptogramSettings
from book_studio.kinds.plugins.dot_to_dot.kind import DotToDotSettings
from book_studio.kinds.plugins.maze.kind import MazeSettings
from book_studio.kinds.plugins.papercraft.kind import PapercraftSettings
from book_studio.kinds.plugins.planner.kind import PlannerSettings
from book_studio.kinds.plugins.sudoku.kind import SudokuBriefing
from book_studio.kinds.plugins.word_search.kind import WordSearchBriefing, WordSearchSettings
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

PUZZLE_ART_BLOCK = "puzzle_art"
SOLUTION_ART_BLOCK = "solution_art"
PROCEDURAL_KINDS = frozenset(
    {
        "word_search",
        "crossword",
        "maze",
        "dot_to_dot",
        "sudoku",
        "cryptogram",
        "planner",
        "papercraft",
    }
)
# Pages with nothing to solve: no answer-key page.
NO_SOLUTION_KINDS = frozenset({"planner", "papercraft"})
PUZZLE_KINDS = PROCEDURAL_KINDS | {"activity_book"}

DEFAULT_ACTIVITY_SECTIONS: tuple[tuple[str, str], ...] = (
    ("maze", "Labirintos"),
    ("dot_to_dot", "Ligar pontos"),
    ("word_search", "Caça-palavras"),
    ("sudoku", "Sudoku"),
)


@dataclass
class PuzzleSectionState:
    id: str
    kind: str
    title: str
    position: int


@dataclass
class PuzzlePageState:
    """One puzzle/activity page stored in ``Page.data`` + two rendered image blocks."""

    id: str
    section_id: str
    kind: str
    index: int
    title: str = ""
    theme: str = ""
    seed: int = 1
    status: str = "pending"
    error: str | None = None
    words: list[str] = field(default_factory=list)
    payload: dict[str, Any] | None = None
    validation_issues: list[str] = field(default_factory=list)
    review: dict[str, Any] | None = None
    updated_at: datetime | None = None
    puzzle_block_id: str | None = None
    puzzle_revision_id: str | None = None
    solution_block_id: str | None = None
    solution_revision_id: str | None = None

    _DATA_FIELDS = (
        "title",
        "theme",
        "seed",
        "status",
        "error",
        "words",
        "payload",
        "validation_issues",
        "review",
    )

    def data(self) -> dict[str, Any]:
        out = {k: getattr(self, k) for k in self._DATA_FIELDS}
        out["updated_at"] = self.updated_at.isoformat() if self.updated_at else None
        return out

    @classmethod
    def from_page(
        cls, page: Page, section_id: str, kind: str, index: int, blocks: list[Block]
    ) -> PuzzlePageState:
        d = page.data
        state = cls(id=page.id, section_id=section_id, kind=kind, index=index)
        for key in cls._DATA_FIELDS:
            if key in d:
                setattr(state, key, d[key])
        state.words = list(d.get("words") or [])
        state.validation_issues = list(d.get("validation_issues") or [])
        state.updated_at = datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None
        for b in blocks:
            if b.type == PUZZLE_ART_BLOCK:
                state.puzzle_block_id = b.id
                state.puzzle_revision_id = b.revision_id
            elif b.type == SOLUTION_ART_BLOCK:
                state.solution_block_id = b.id
                state.solution_revision_id = b.revision_id
        return state


@dataclass
class PuzzleBook:
    ws: WorkspaceId
    id: str
    kind: str
    title: str
    language: str
    briefing_raw: dict[str, Any] | None
    settings_raw: dict[str, Any]
    sections: list[PuzzleSectionState]
    pages: list[PuzzlePageState]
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
        themes = self.guide_themes or self.themes
        if themes:
            return f"Coletânea de atividades temáticas: {', '.join(themes[:5])}."
        return ""

    @property
    def guide_themes(self) -> list[str]:
        """Themes planned in the guide (one per block); the briefing's are the fallback."""
        bible = self.bible
        if bible is None:
            return []
        return [b.label.strip() for b in bible.beats if b.label.strip()]

    @property
    def word_search_briefing(self) -> WordSearchBriefing | None:
        if self.kind != "word_search" or not self.briefing_raw:
            return None
        return WordSearchBriefing.model_validate(self.briefing_raw)

    @property
    def word_search_settings(self) -> WordSearchSettings:
        return (
            WordSearchSettings.model_validate(self.settings_raw)
            if self.kind == "word_search"
            else WordSearchSettings()
        )

    @property
    def crossword_briefing(self) -> CrosswordBriefing | None:
        if self.kind != "crossword" or not self.briefing_raw:
            return None
        return CrosswordBriefing.model_validate(self.briefing_raw)

    @property
    def crossword_settings(self) -> CrosswordSettings:
        return (
            CrosswordSettings.model_validate(self.settings_raw)
            if self.kind == "crossword"
            else CrosswordSettings()
        )

    @property
    def maze_settings(self) -> MazeSettings:
        return (
            MazeSettings.model_validate(self.settings_raw)
            if self.kind == "maze"
            else MazeSettings()
        )

    @property
    def dot_to_dot_settings(self) -> DotToDotSettings:
        return (
            DotToDotSettings.model_validate(self.settings_raw)
            if self.kind == "dot_to_dot"
            else DotToDotSettings()
        )

    @property
    def sudoku_briefing(self) -> SudokuBriefing | None:
        if self.kind != "sudoku" or not self.briefing_raw:
            return None
        return SudokuBriefing.model_validate(self.briefing_raw)

    @property
    def cryptogram_settings(self) -> CryptogramSettings:
        return (
            CryptogramSettings.model_validate(self.settings_raw)
            if self.kind == "cryptogram"
            else CryptogramSettings()
        )

    @property
    def planner_settings(self) -> PlannerSettings:
        return (
            PlannerSettings.model_validate(self.settings_raw)
            if self.kind == "planner"
            else PlannerSettings()
        )

    @property
    def papercraft_settings(self) -> PapercraftSettings:
        return (
            PapercraftSettings.model_validate(self.settings_raw)
            if self.kind == "papercraft"
            else PapercraftSettings()
        )

    @property
    def provider(self) -> str:
        """The workspace's AI provider (empty = automatic); never a per-book setting."""
        return self.ai.provider

    @property
    def model(self) -> str | None:
        return self.ai.model

    @property
    def style_prompt(self) -> str:
        return str(self.settings_raw.get("style_prompt", ""))

    @property
    def themes(self) -> list[str]:
        if self.briefing_raw and isinstance(self.briefing_raw.get("themes"), list):
            return [str(t) for t in self.briefing_raw["themes"] if str(t).strip()]
        return []

    @property
    def puzzle_count(self) -> int:
        if self.briefing_raw and isinstance(self.briefing_raw.get("puzzle_count"), int):
            return int(self.briefing_raw["puzzle_count"])
        return 12

    @property
    def audience(self) -> str:
        if self.briefing_raw and isinstance(self.briefing_raw.get("audience"), str):
            return str(self.briefing_raw["audience"])
        return "adultos"

    @property
    def base_seed(self) -> int:
        raw = self.settings_raw.get("seed")
        return int(raw) if isinstance(raw, int) else 1001

    @property
    def answer_key(self) -> bool:
        return bool(self.settings_raw.get("answer_key", True))

    def section(self, section_id: str) -> PuzzleSectionState:
        for s in self.sections:
            if s.id == section_id:
                return s
        raise NotFoundError(f"seção '{section_id}' não encontrada")

    def page(self, page_id: str) -> PuzzlePageState:
        for p in self.pages:
            if p.id == page_id:
                return p
        raise NotFoundError(f"página '{page_id}' não encontrada")


@dataclass
class Services:
    session: Session
    publications: PublicationService
    assets: AssetService
    identity: IdentityService


class PuzzleStore:
    """Loads and persists a puzzle/activity book through application services only."""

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

    def load(self) -> PuzzleBook:
        with self.services() as sv:
            tree = sv.publications.tree(self.ws, self.publication_id)
            pub = tree.publication
            if pub.kind not in PUZZLE_KINDS:
                raise InvalidInputError(f"'{pub.kind}' não é um tipo de puzzle ou atividade")

            body_sections = [st for st in tree.sections if st.section.role is SectionRole.BODY]
            # For activity_book: seed default typed sections when still untyped
            if pub.kind == "activity_book" and (
                not body_sections
                or (len(body_sections) == 1 and body_sections[0].section.kind == "activity_book")
            ):
                for old in body_sections:
                    sv.publications.delete_section(self.ws, old.section.id)
                for sec_kind, sec_title in DEFAULT_ACTIVITY_SECTIONS:
                    sv.publications.add_section(
                        self.ws, self.publication_id, SectionRole.BODY, sec_title, kind=sec_kind
                    )
                tree = sv.publications.tree(self.ws, self.publication_id)
                body_sections = [st for st in tree.sections if st.section.role is SectionRole.BODY]
            elif not body_sections:
                sv.publications.add_section(
                    self.ws, self.publication_id, SectionRole.BODY, "Puzzles", kind=pub.kind
                )
                tree = sv.publications.tree(self.ws, self.publication_id)
                body_sections = [st for st in tree.sections if st.section.role is SectionRole.BODY]

            identity = sv.identity.get(self.ws, self.publication_id)
            ai = ai_choice(self.runtime, sv.session)
            cover = ensure_cover_state(sv.publications, self.ws, self.publication_id, tree)

        sections: list[PuzzleSectionState] = []
        pages: list[PuzzlePageState] = []
        running_index = 1
        for st in body_sections:
            sec_kind = st.section.kind if st.section.kind in PROCEDURAL_KINDS else "maze"
            sections.append(
                PuzzleSectionState(
                    id=st.section.id,
                    kind=sec_kind,
                    title=st.section.title,
                    position=st.section.position,
                )
            )
            for pt in st.pages:
                pages.append(
                    PuzzlePageState.from_page(
                        pt.page, st.section.id, sec_kind, running_index, pt.blocks
                    )
                )
                running_index += 1

        return PuzzleBook(
            ws=self.ws,
            id=pub.id,
            kind=pub.kind,
            title=pub.title,
            language=pub.language,
            briefing_raw=dict(pub.briefing) if pub.briefing else None,
            settings_raw=dict(pub.settings),
            sections=sections,
            pages=pages,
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

    def save_bible(self, bible: GuideBible | None) -> None:
        with self.services() as sv:
            sv.identity.set_bible(
                self.ws, self.publication_id, bible.model_dump() if bible is not None else None
            )

    def add_section(self, kind: str, title: str) -> PuzzleSectionState:
        if kind not in PROCEDURAL_KINDS:
            raise InvalidInputError(f"Tipo de seção não suportado: '{kind}'")
        with self.services() as sv:
            sec = sv.publications.add_section(
                self.ws, self.publication_id, SectionRole.BODY, title, kind=kind
            )
        return PuzzleSectionState(id=sec.id, kind=sec.kind, title=sec.title, position=sec.position)

    def delete_section(self, section_id: str) -> None:
        with self.services() as sv:
            sv.publications.delete_section(self.ws, section_id)

    def save_page(self, page: PuzzlePageState) -> None:
        with self.services() as sv:
            sv.publications.update_page(self.ws, page.id, data=page.data())

    def replace_section_pages(
        self, section_id: str, pages: list[PuzzlePageState]
    ) -> list[PuzzlePageState]:
        with self.services() as sv:
            created = sv.publications.replace_pages(
                self.ws, section_id, [p.data() for p in pages], template="puzzle"
            )
        for state, page in zip(pages, created, strict=True):
            state.id = page.id
            state.section_id = section_id
            state.puzzle_block_id = state.puzzle_revision_id = None
            state.solution_block_id = state.solution_revision_id = None
        return pages

    def add_page(self, section_id: str, state: PuzzlePageState) -> PuzzlePageState:
        with self.services() as sv:
            page = sv.publications.add_page(
                self.ws, section_id, template="puzzle", data=state.data()
            )
        state.id = page.id
        state.section_id = section_id
        return state

    def delete_page(self, page_id: str) -> None:
        with self.services() as sv:
            sv.publications.delete_page(self.ws, page_id)

    def put_png_bytes(
        self,
        png_bytes: bytes,
        name: str,
        prov: Provenance,
        asset_id: str | None = None,
    ) -> str:
        with self.services() as sv:
            if asset_id is None:
                asset_id = sv.assets.create_asset(
                    self.ws, MediaType.IMAGE, name, self.publication_id
                ).id
            rev = sv.assets.add_revision(self.ws, asset_id, png_bytes, "image/png", prov)
            sv.session.commit()
        return rev.id

    def put_pdf(self, pdf_bytes: bytes, name: str, prov: Provenance) -> str:
        with self.services() as sv:
            asset = sv.assets.create_asset(self.ws, MediaType.DOCUMENT, name, self.publication_id)
            rev = sv.assets.add_revision(self.ws, asset.id, pdf_bytes, "application/pdf", prov)
            sv.session.commit()
        return rev.id

    def read(self, revision_id: str) -> bytes:
        with self.services() as sv:
            return sv.assets.read_revision(self.ws, revision_id)[0]

    def asset_of(self, revision_id: str) -> str:
        with self.services() as sv:
            return sv.assets.get_revision(self.ws, revision_id).asset_id

    def set_page_images(
        self, page: PuzzlePageState, puzzle_rev_id: str, solution_rev_id: str
    ) -> None:
        with self.services() as sv:
            if page.puzzle_block_id is None:
                b = sv.publications.add_block(self.ws, page.id, PUZZLE_ART_BLOCK, {}, puzzle_rev_id)
                page.puzzle_block_id = b.id
            else:
                sv.publications.update_block(
                    self.ws, page.puzzle_block_id, revision_id=puzzle_rev_id
                )

            if page.solution_block_id is None:
                sb = sv.publications.add_block(
                    self.ws, page.id, SOLUTION_ART_BLOCK, {}, solution_rev_id
                )
                page.solution_block_id = sb.id
            else:
                sv.publications.update_block(
                    self.ws, page.solution_block_id, revision_id=solution_rev_id
                )
        page.puzzle_revision_id = puzzle_rev_id
        page.solution_revision_id = solution_rev_id


def puzzle_provenance(
    source: GeneratorSource, *, seed: int | None = None, **extra: Any
) -> Provenance:
    return Provenance(
        source=source,
        created_at=utcnow(),
        seed=seed,
        generator_version="puzzles-v2",
        extra=extra,
    )
