"""HTTP API for the comics studio (``/api/comics/{publication_id}/...``)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from book_studio.assets.application.service import MediaType
from book_studio.production.application.rendering import PANEL_LAYOUTS
from book_studio.shared.clock import utcnow
from book_studio.studio.comics import pipeline
from book_studio.studio.comics.book import ComicPageState, ComicStore
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/comics/{publication_id}", tags=["comics"], responses=ERROR_RESPONSES)


class ComicCharacterOut(BaseModel):
    id: str
    name: str
    description: str
    sheet_status: str
    sheet_revision_id: str | None


class ComicPageOut(BaseModel):
    id: str
    index: int
    title: str
    layout: str
    panels: list[dict[str, Any]]
    status: str
    error: str | None
    art_revision_id: str | None
    updated_at: datetime | None

    @classmethod
    def of(cls, p: ComicPageState) -> ComicPageOut:
        return cls(
            id=p.id,
            index=p.index,
            title=p.title,
            layout=p.layout,
            panels=p.panels,
            status=p.status,
            error=p.error,
            art_revision_id=p.art_revision_id,
            updated_at=p.updated_at,
        )


class ComicExportOut(BaseModel):
    name: str
    revision_id: str
    byte_size: int
    created_at: datetime


class ComicReviewOut(BaseModel):
    reading_direction: str
    screentone: bool
    total_pages: int
    ready_pages: int
    issues: list[str]
    ok: bool


class ComicBookOut(BaseModel):
    id: str
    kind: str
    title: str
    language: str
    briefing_ready: bool
    reading_direction: str
    screentone: bool
    anchor_revision_id: str | None
    available_layouts: list[str]
    characters: list[ComicCharacterOut]
    pages: list[ComicPageOut]
    review: ComicReviewOut
    exports: list[ComicExportOut]


class CharacterCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=600)


class PageCreateIn(BaseModel):
    title: str = Field(default="", max_length=200)
    layout: str = Field(default="dramatic_4")


class PagePatchIn(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    layout: str | None = None
    panels: list[dict[str, Any]] | None = None
    compose: bool = False


def _book_out(store: ComicStore) -> ComicBookOut:
    book = store.load()
    with store.services() as sv:
        docs = sv.assets.latest_by_publication(store.ws, store.publication_id, MediaType.DOCUMENT)
    exports = [
        ComicExportOut(
            name=a.name, revision_id=r.id, byte_size=r.byte_size, created_at=r.created_at
        )
        for a, r in docs
    ]
    chars = [
        ComicCharacterOut(
            id=c.id,
            name=c.name,
            description=c.description,
            sheet_status=c.sheet_status.value,
            sheet_revision_id=c.sheet_revision_id,
        )
        for c in book.identity.characters
    ]
    rev = pipeline.review_comic(book)
    return ComicBookOut(
        id=book.id,
        kind=book.kind,
        title=book.title,
        language=book.language,
        briefing_ready=book.briefing_raw is not None,
        reading_direction=book.reading_direction,
        screentone=book.screentone,
        anchor_revision_id=book.identity.anchor_revision_id,
        available_layouts=list(PANEL_LAYOUTS.keys()),
        characters=chars,
        pages=[ComicPageOut.of(p) for p in book.pages],
        review=ComicReviewOut(**rev),
        exports=exports,
    )


@router.get("", response_model=ComicBookOut, operation_id="get_comic_book")
def get_comic_book(publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep) -> ComicBookOut:
    return _book_out(ComicStore(runtime, ws, publication_id))


@router.post("/characters", response_model=ComicBookOut, operation_id="add_comic_character")
def add_comic_character(
    publication_id: str, body: CharacterCreateIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> ComicBookOut:
    store = ComicStore(runtime, ws, publication_id)
    store.load()
    store.add_character(body.name.strip(), body.description.strip())
    return _book_out(store)


@router.delete("/characters/{character_id}", status_code=204, operation_id="delete_comic_character")
def delete_comic_character(
    publication_id: str, character_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> None:
    store = ComicStore(runtime, ws, publication_id)
    store.load()
    store.delete_character(character_id)


@router.post("/pages", response_model=ComicPageOut, operation_id="add_comic_page")
def add_comic_page(
    publication_id: str, body: PageCreateIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> ComicPageOut:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    idx = len(book.pages) + 1
    layout = body.layout if body.layout in PANEL_LAYOUTS else "dramatic_4"
    panels = [{"prompt": "", "sfx": "", "balloons": []} for _ in range(len(PANEL_LAYOUTS[layout]))]
    state = ComicPageState(
        id="",
        index=idx,
        title=body.title.strip() or f"Página {idx}",
        layout=layout,
        panels=panels,
        status="pending",
        updated_at=utcnow(),
    )
    created = store.add_page(book, state)
    return ComicPageOut.of(created)


@router.patch("/pages/{page_id}", response_model=ComicPageOut, operation_id="update_comic_page")
def update_comic_page(
    publication_id: str,
    page_id: str,
    body: PagePatchIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> ComicPageOut:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)
    if body.title is not None:
        page.title = body.title.strip()
    if body.layout is not None and body.layout in PANEL_LAYOUTS:
        page.layout = body.layout
    if body.panels is not None:
        page.panels = body.panels
    if body.compose:
        pipeline.render_comic_page(store, book, page, use_ai=False)
    else:
        page.updated_at = utcnow()
        store.save_page(page)
    return ComicPageOut.of(page)


@router.delete("/pages/{page_id}", status_code=204, operation_id="delete_comic_page")
def delete_comic_page(
    publication_id: str, page_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> None:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    book.page(page_id)
    store.delete_page(page_id)


@router.post("/jobs/{job}", operation_id="enqueue_comic_job")
def enqueue_comic_job(
    publication_id: str,
    job: Literal["script", "anchor", "sheet", "page", "pages", "export"],
    payload: dict[str, Any] | None,
    runtime: RuntimeDep,
    jobs: JobsDep,
    ws: WorkspaceDep,
) -> dict[str, str]:
    ComicStore(runtime, ws, publication_id).load()
    created = jobs.enqueue(ws, f"comics.{job}", payload or {}, publication_id=publication_id)
    return {"id": created.id, "type": created.type}
