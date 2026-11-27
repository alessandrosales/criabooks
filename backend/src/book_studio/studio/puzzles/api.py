"""HTTP API for the puzzle & mixed-section activity studio (``/api/puzzles/{publication_id}``)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from book_studio.assets.application.service import MediaType
from book_studio.shared.clock import utcnow
from book_studio.studio.puzzles import pipeline
from book_studio.studio.puzzles.book import (
    PuzzlePageState,
    PuzzleSectionState,
    PuzzleStore,
)
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/puzzles/{publication_id}", tags=["puzzles"], responses=ERROR_RESPONSES)


class PuzzleSectionOut(BaseModel):
    id: str
    kind: str
    title: str
    position: int

    @classmethod
    def of(cls, s: PuzzleSectionState) -> PuzzleSectionOut:
        return cls(id=s.id, kind=s.kind, title=s.title, position=s.position)


class PuzzlePageOut(BaseModel):
    id: str
    section_id: str
    kind: str
    index: int
    title: str
    theme: str
    seed: int
    status: str
    error: str | None
    words: list[str]
    payload: dict[str, Any] | None
    validation_issues: list[str]
    puzzle_revision_id: str | None
    solution_revision_id: str | None
    updated_at: datetime | None

    @classmethod
    def of(cls, p: PuzzlePageState) -> PuzzlePageOut:
        return cls(
            id=p.id,
            section_id=p.section_id,
            kind=p.kind,
            index=p.index,
            title=p.title,
            theme=p.theme,
            seed=p.seed,
            status=p.status,
            error=p.error,
            words=p.words,
            payload=p.payload,
            validation_issues=p.validation_issues,
            puzzle_revision_id=p.puzzle_revision_id,
            solution_revision_id=p.solution_revision_id,
            updated_at=p.updated_at,
        )


class PuzzleExportOut(BaseModel):
    name: str
    revision_id: str
    byte_size: int
    created_at: datetime


class PuzzleBookOut(BaseModel):
    id: str
    kind: str
    title: str
    language: str
    briefing_ready: bool
    themes: list[str]
    puzzle_count: int
    answer_key: bool
    settings: dict[str, Any]
    sections: list[PuzzleSectionOut]
    pages: list[PuzzlePageOut]
    exports: list[PuzzleExportOut]


class SectionCreateIn(BaseModel):
    kind: Literal["word_search", "crossword", "maze", "dot_to_dot", "sudoku", "cryptogram"]
    title: str = Field(min_length=1, max_length=120)


class PagePatchIn(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    theme: str | None = Field(default=None, max_length=120)
    seed: int | None = Field(default=None, ge=1)
    words: list[str] | None = None
    clues: dict[str, str] | None = None
    regenerate: bool = False


class PageCreateIn(BaseModel):
    section_id: str | None = None
    title: str = Field(default="", max_length=200)
    theme: str = Field(default="", max_length=120)


def _book_out(store: PuzzleStore) -> PuzzleBookOut:
    book = store.load()
    with store.services() as sv:
        docs = sv.assets.latest_by_publication(store.ws, store.publication_id, MediaType.DOCUMENT)
    exports = [
        PuzzleExportOut(
            name=asset.name,
            revision_id=rev.id,
            byte_size=rev.byte_size,
            created_at=rev.created_at,
        )
        for asset, rev in docs
    ]
    return PuzzleBookOut(
        id=book.id,
        kind=book.kind,
        title=book.title,
        language=book.language,
        briefing_ready=book.briefing_raw is not None,
        themes=book.themes,
        puzzle_count=book.puzzle_count,
        answer_key=book.answer_key,
        settings=book.settings_raw,
        sections=[PuzzleSectionOut.of(s) for s in book.sections],
        pages=[PuzzlePageOut.of(p) for p in book.pages],
        exports=exports,
    )


@router.get("", response_model=PuzzleBookOut, operation_id="get_puzzle_book")
def get_puzzle_book(publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep) -> PuzzleBookOut:
    return _book_out(PuzzleStore(runtime, ws, publication_id))


@router.post("/sections", response_model=PuzzleSectionOut, operation_id="add_puzzle_section")
def add_puzzle_section(
    publication_id: str,
    body: SectionCreateIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> PuzzleSectionOut:
    store = PuzzleStore(runtime, ws, publication_id)
    store.load()
    sec = store.add_section(body.kind, body.title.strip())
    return PuzzleSectionOut.of(sec)


@router.delete("/sections/{section_id}", status_code=204, operation_id="delete_puzzle_section")
def delete_puzzle_section(
    publication_id: str, section_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> None:
    store = PuzzleStore(runtime, ws, publication_id)
    book = store.load()
    book.section(section_id)
    store.delete_section(section_id)


@router.post("/pages", response_model=PuzzlePageOut, operation_id="add_puzzle_page")
def add_puzzle_page(
    publication_id: str,
    body: PageCreateIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> PuzzlePageOut:
    store = PuzzleStore(runtime, ws, publication_id)
    book = store.load()
    target_sec = book.section(body.section_id) if body.section_id else book.sections[0]
    idx = len(book.pages) + 1
    default_theme = book.themes[(idx - 1) % len(book.themes)] if book.themes else book.title
    theme = body.theme.strip() or default_theme
    prefix = pipeline.KIND_PREFIX.get(target_sec.kind, "Atividade")
    state = PuzzlePageState(
        id="",
        section_id=target_sec.id,
        kind=target_sec.kind,
        index=idx,
        title=body.title.strip() or f"{prefix} #{idx}",
        theme=theme,
        seed=book.base_seed + idx,
        status="pending",
        updated_at=utcnow(),
    )
    created = store.add_page(target_sec.id, state)
    return PuzzlePageOut.of(created)


@router.patch("/pages/{page_id}", response_model=PuzzlePageOut, operation_id="update_puzzle_page")
def update_puzzle_page(
    publication_id: str,
    page_id: str,
    body: PagePatchIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> PuzzlePageOut:
    store = PuzzleStore(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)

    if body.title is not None:
        page.title = body.title.strip()
    if body.theme is not None:
        page.theme = body.theme.strip()
    if body.seed is not None:
        page.seed = body.seed
    if body.words is not None:
        page.words = [w.strip() for w in body.words if w.strip()]

    if body.clues is not None and page.kind == "crossword" and page.payload:
        pipeline.update_crossword_clues(store, book, page, body.clues)
    elif body.regenerate or body.words is not None or body.seed is not None:
        pipeline.generate_puzzle_page(store, book, page, use_llm_clues=False)
    else:
        page.updated_at = utcnow()
        store.save_page(page)
        if page.payload:
            pipeline.render_puzzle_page(store, book, page)

    return PuzzlePageOut.of(page)


@router.delete("/pages/{page_id}", status_code=204, operation_id="delete_puzzle_page")
def delete_puzzle_page(
    publication_id: str, page_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> None:
    store = PuzzleStore(runtime, ws, publication_id)
    book = store.load()
    book.page(page_id)
    store.delete_page(page_id)


@router.post("/jobs/{job}", operation_id="enqueue_puzzle_job")
def enqueue_puzzle_job(
    publication_id: str,
    job: Literal["outline", "generate", "page", "export"],
    payload: dict[str, Any] | None,
    runtime: RuntimeDep,
    jobs: JobsDep,
    ws: WorkspaceDep,
) -> dict[str, str]:
    PuzzleStore(runtime, ws, publication_id).load()
    created = jobs.enqueue(
        ws,
        f"puzzles.{job}",
        payload or {},
        publication_id=publication_id,
    )
    return {"id": created.id, "type": created.type}
