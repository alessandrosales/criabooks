"""HTTP API for the comics studio (``/api/comics/{publication_id}/...``)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Annotated, Any, Literal

import anyio
from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from book_studio.assets.application.service import MediaType
from book_studio.kinds.plugins._illustrated.identity import (
    DetailLevel,
    kind_preset_path,
    kind_presets,
    preset_label,
)
from book_studio.production.application.rendering import PANEL_LAYOUTS
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio import guide
from book_studio.studio.comics import pipeline
from book_studio.studio.comics.book import (
    ComicBook,
    ComicPageState,
    ComicStore,
    comic_provenance,
    keep_internal_fields,
)
from book_studio.studio.print_export import CoverGeometryOut, CoverIn, CoverOut, Preflight
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/comics/{publication_id}", tags=["comics"], responses=ERROR_RESPONSES)
catalog = APIRouter(prefix="/comics", tags=["comics"], responses=ERROR_RESPONSES)


@catalog.get(
    "/presets/{kind}/{name}",
    response_class=FileResponse,
    operation_id="get_comic_preset",
)
def comic_preset_image(kind: str, name: str) -> FileResponse:
    """One of the Kind's sample reference pages (only files listed in its folder are served)."""
    path = kind_preset_path(f"{kind}/{name}")
    if path is None:
        raise NotFoundError("Imagem de referência não encontrada")
    return FileResponse(path, headers={"Cache-Control": "public, max-age=86400"})


class ComicCharacterOut(BaseModel):
    id: str
    name: str
    description: str
    sheet_status: str
    sheet_revision_id: str | None
    error: str | None = None


class ComicPageOut(BaseModel):
    id: str
    index: int
    title: str
    layout: str
    panels: list[dict[str, Any]]
    status: str
    error: str | None
    art_revision_id: str | None
    review: dict[str, Any] | None = None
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
            review=p.review,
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


class ComicAnchorPresetOut(BaseModel):
    key: str
    label: str
    selected: bool


class ComicAnchorReferencesOut(BaseModel):
    """Images that guide the comic's style anchor: the Kind's samples and the author's uploads."""

    presets: list[ComicAnchorPresetOut]
    uploads: list[str]

    @classmethod
    def of(cls, book: ComicBook) -> ComicAnchorReferencesOut:
        chosen = set(pipeline.anchor_preset_keys(book))
        return cls(
            presets=[
                ComicAnchorPresetOut(key=k, label=preset_label(k), selected=k in chosen)
                for k in kind_presets(book.kind)
            ],
            uploads=pipeline.anchor_upload_ids(book),
        )


class ComicBookOut(BaseModel):
    id: str
    kind: str
    title: str
    language: str
    synopsis: str
    briefing_ready: bool
    page_count: int
    unit_label: str
    bible: dict[str, Any] | None
    reading_direction: str
    screentone: bool
    anchor_revision_id: str | None
    anchor_detail_level: DetailLevel
    anchor_references: ComicAnchorReferencesOut
    available_layouts: list[str]
    characters: list[ComicCharacterOut]
    pages: list[ComicPageOut]
    cover: CoverOut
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
            error=c.error,
        )
        for c in book.identity.characters
    ]
    rev = pipeline.review_comic(book)
    return ComicBookOut(
        id=book.id,
        kind=book.kind,
        title=book.title,
        language=book.language,
        synopsis=book.synopsis,
        briefing_ready=book.briefing_raw is not None,
        page_count=book.page_count,
        unit_label=pipeline.unit_label(book),
        bible=book.bible.model_dump() if book.bible is not None else None,
        reading_direction=book.reading_direction,
        screentone=book.screentone,
        anchor_revision_id=book.identity.anchor_revision_id,
        anchor_detail_level=book.anchor_detail_level,
        anchor_references=ComicAnchorReferencesOut.of(book),
        available_layouts=list(PANEL_LAYOUTS.keys()),
        characters=chars,
        pages=[ComicPageOut.of(p) for p in book.pages],
        cover=CoverOut.of(book.cover),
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


class CharacterPatchIn(BaseModel):
    description: str = Field(default="", max_length=600)


@router.patch(
    "/characters/{character_id}", response_model=ComicBookOut, operation_id="patch_comic_character"
)
def patch_comic_character(
    publication_id: str,
    character_id: str,
    body: CharacterPatchIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> ComicBookOut:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    char = next((c for c in book.identity.characters if c.id == character_id), None)
    if char is None:
        raise NotFoundError("Personagem não encontrado")
    store.update_character(replace(char, description=body.description.strip()))
    return _book_out(store)


class GuideBibleIn(BaseModel):
    bible: guide.GuideBible | None


@router.put("/bible", response_model=ComicBookOut, operation_id="set_comic_bible")
def set_comic_bible(
    publication_id: str, body: GuideBibleIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> ComicBookOut:
    store = ComicStore(runtime, ws, publication_id)
    store.load()
    store.save_bible(body.bible)
    return _book_out(store)


@router.post("/anchor", response_model=ComicBookOut, operation_id="upload_comic_anchor")
async def upload_comic_anchor(
    publication_id: str,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
    image: Annotated[UploadFile, File()],
) -> ComicBookOut:
    """Uses an uploaded image as the comic's style anchor."""
    store = ComicStore(runtime, ws, publication_id)
    store.load()
    png = await guide.read_image_upload(image)
    rev = store.put_png(png, "anchor.png", comic_provenance(GeneratorSource.UPLOAD))
    store.set_anchor(rev)
    return _book_out(store)


@router.delete("/anchor", response_model=ComicBookOut, operation_id="clear_comic_anchor")
def clear_comic_anchor(publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep) -> ComicBookOut:
    store = ComicStore(runtime, ws, publication_id)
    store.load()
    store.set_anchor(None)
    return _book_out(store)


class ComicAnchorReferencesIn(BaseModel):
    presets: list[str] = Field(default_factory=list, max_length=20)
    uploads: list[str] = Field(default_factory=list, max_length=20)


@router.put(
    "/anchor/references",
    response_model=ComicBookOut,
    operation_id="set_comic_anchor_references",
)
def set_comic_anchor_references(
    publication_id: str, body: ComicAnchorReferencesIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> ComicBookOut:
    """Chooses which Kind sample pages and uploads guide the next anchor."""
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    available = set(kind_presets(book.kind))
    own = pipeline.anchor_upload_ids(book)
    store.save_story(
        anchor_presets=[k for k in body.presets if k in available],
        anchor_uploads=[r for r in own if r in body.uploads],
    )
    return _book_out(store)


@router.post(
    "/anchor/references",
    response_model=ComicBookOut,
    operation_id="add_comic_anchor_references",
)
async def add_comic_anchor_references(
    publication_id: str,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
    images: Annotated[list[UploadFile], File()],
) -> ComicBookOut:
    """Adds the author's own reference images to guide the next anchor."""
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    uploads = pipeline.anchor_upload_ids(book)
    if len(uploads) + len(images) > 10:
        raise InvalidInputError("Use no máximo 10 imagens de referência próprias")
    for image in images:
        png = await guide.read_image_upload(image)
        rev = store.put_png(png, "anchor-reference.png", comic_provenance(GeneratorSource.UPLOAD))
        uploads.append(rev)
    store.save_story(anchor_uploads=uploads)
    return _book_out(store)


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
        page.panels = keep_internal_fields(page.panels, body.panels)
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


@router.put("/cover", response_model=CoverOut, operation_id="set_comic_cover")
def set_comic_cover(
    publication_id: str, body: CoverIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> CoverOut:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    book.cover.title = body.title.strip()
    book.cover.prompt = body.prompt.strip()
    store.save_cover(book.cover)
    return CoverOut.of(book.cover)


@router.get("/preflight", response_model=Preflight, operation_id="get_comic_preflight")
async def get_comic_preflight(
    publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> Preflight:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    return await anyio.to_thread.run_sync(pipeline.preflight, store, book, runtime.pdfx)


@router.get(
    "/cover-geometry",
    response_model=CoverGeometryOut,
    operation_id="get_comic_cover_geometry",
)
async def get_comic_cover_geometry(
    publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> CoverGeometryOut:
    store = ComicStore(runtime, ws, publication_id)
    book = store.load()
    return await anyio.to_thread.run_sync(pipeline.geometry, store, book, runtime.pdfx)


@router.post("/jobs/{job}", operation_id="enqueue_comic_job")
def enqueue_comic_job(
    publication_id: str,
    job: Literal[
        "script",
        "bible",
        "concept",
        "anchor",
        "sheet",
        "page",
        "pages",
        "page_edit",
        "review",
        "cover",
        "export",
    ],
    payload: dict[str, Any] | None,
    runtime: RuntimeDep,
    jobs: JobsDep,
    ws: WorkspaceDep,
) -> dict[str, str]:
    ComicStore(runtime, ws, publication_id).load()
    created = jobs.enqueue(ws, f"comics.{job}", payload or {}, publication_id=publication_id)
    return {"id": created.id, "type": created.type}
