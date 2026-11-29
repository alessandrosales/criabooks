"""HTTP API of the coloring book studio (``/api/coloring/{publication_id}/...``).

Fast edits run in the request; anything that calls a provider is enqueued as a job
(``POST /jobs/{type}``) and its progress arrives over the jobs SSE stream.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Annotated, Any, Literal

import anyio
from fastapi import APIRouter, File, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from book_studio.assets.application.service import MediaType
from book_studio.kinds.plugins._illustrated.identity import DetailLevel
from book_studio.kinds.plugins.coloring_book.brief import StoryBible
from book_studio.kinds.plugins.coloring_book.presets import CATEGORY_META, builtin_presets
from book_studio.shared.errors import InvalidInputError, NotFoundError
from book_studio.studio.coloring import book_review, export, pipeline, reports
from book_studio.studio.coloring.book import Book, BookCharacter, BookStore, PageState
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(
    prefix="/coloring/{publication_id}", tags=["coloring"], responses=ERROR_RESPONSES
)
catalog = APIRouter(prefix="/coloring", tags=["coloring"], responses=ERROR_RESPONSES)

_MAX_IMAGE = 15 * 1024 * 1024


# -- views ---------------------------------------------------------------------------
class ReviewCheckOut(BaseModel):
    ok: bool
    notes: str = ""
    found: str | None = None


class PageReviewOut(BaseModel):
    """The AI review of the page's current image (a review of an older image is dropped)."""

    ok: bool
    checked_at: datetime | None = None
    expected_text: str = ""
    text: ReviewCheckOut | None = None
    deformation: ReviewCheckOut | None = None
    style: ReviewCheckOut | None = None
    error: str | None = None

    @classmethod
    def of(cls, p: PageState) -> PageReviewOut | None:
        r = p.review
        if not r or not p.art_revision_id or r.get("revision_id") != p.art_revision_id:
            return None
        if r.get("error"):
            return cls(ok=False, error=str(r["error"]))
        return cls.model_validate(r)


class ColoringPageOut(BaseModel):
    id: str
    index: int
    title: str
    prompt: str
    caption_text: str
    character_ids: list[str]
    beat: str
    status: str
    error: str | None
    art_revision_id: str | None
    raw_revision_id: str | None
    width_px: int | None
    height_px: int | None
    line_main_mm: float | None
    tiny_regions: int | None
    line_fixed_px: int
    updated_at: datetime | None
    review: PageReviewOut | None = None

    @classmethod
    def of(cls, p: PageState) -> ColoringPageOut:
        return cls(
            id=p.id,
            index=p.index,
            title=p.title,
            prompt=p.prompt,
            caption_text=p.caption_text,
            character_ids=p.character_ids,
            beat=p.beat,
            status=p.status,
            error=p.error,
            art_revision_id=p.art_revision_id,
            raw_revision_id=p.raw_revision_id,
            width_px=p.width_px,
            height_px=p.height_px,
            line_main_mm=p.line_main_mm,
            tiny_regions=p.tiny_regions,
            line_fixed_px=p.line_fixed_px,
            updated_at=p.updated_at,
            review=PageReviewOut.of(p),
        )


class CharacterOut(BaseModel):
    id: str
    name: str
    description: str
    approved: bool
    sheet_status: str
    sheet_revision_id: str | None
    upload_revision_id: str | None
    design: dict[str, Any] | None
    design_fresh: bool
    error: str | None

    @classmethod
    def of(cls, c: BookCharacter) -> CharacterOut:
        return cls(
            id=c.id,
            name=c.name,
            description=c.description,
            approved=c.approved,
            sheet_status=c.sheet_status,
            sheet_revision_id=c.sheet_revision_id,
            upload_revision_id=c.upload_revision_id,
            design=c.design.model_dump() if c.design else None,
            design_fresh=pipeline.design_is_fresh(c),
            error=c.error,
        )


class ColoringCoverOut(BaseModel):
    title: str
    prompt: str
    status: str
    error: str | None
    revision_id: str | None
    updated_at: datetime | None


class ExportOut(BaseModel):
    name: str
    revision_id: str
    byte_size: int
    created_at: datetime


class AnchorPresetOut(BaseModel):
    key: str
    label: str
    selected: bool


class AnchorReferencesOut(BaseModel):
    """Images that guide the style anchor: the category's samples and the author's uploads."""

    presets: list[AnchorPresetOut]
    uploads: list[str]

    @classmethod
    def of(cls, book: Book) -> AnchorReferencesOut:
        chosen = set(pipeline.anchor_preset_keys(book))
        return cls(
            presets=[
                AnchorPresetOut(key=k, label=pipeline.layout_preset_label(k), selected=k in chosen)
                for k in pipeline.layout_presets(book.category)
            ],
            uploads=pipeline.anchor_upload_ids(book),
        )


class PartCheckOut(BaseModel):
    name: str
    label: str
    ok: bool
    notes: str = ""
    found: str | None = None


class PartReviewOut(BaseModel):
    key: str
    label: str
    ok: bool
    checks: list[PartCheckOut] = Field(default_factory=list)
    error: str | None = None


class BookReviewOut(BaseModel):
    """AI review of cover, back cover, spine, cover size and opening/closing pages."""

    checked_at: datetime | None = None
    stale: bool
    items: list[PartReviewOut]
    missing: list[str] = Field(default_factory=list)

    @classmethod
    def of(cls, book: Book) -> BookReviewOut | None:
        raw = book.identity.story.get("book_review")
        if not isinstance(raw, dict):
            return None
        return cls.model_validate(
            {**raw, "stale": raw.get("fingerprint") != book_review.fingerprint(book)}
        )


class BookOut(BaseModel):
    id: str
    title: str
    category: str
    preset_id: str
    preset_name: str
    page_layout: str
    caption_enabled: bool
    context_prompt: str
    premise: str
    synopsis: str
    briefing_ready: bool
    anchor_revision_id: str | None
    anchor_detail_level: DetailLevel
    anchor_references: AnchorReferencesOut
    book_review: BookReviewOut | None = None
    bible: dict[str, Any] | None
    characters: list[CharacterOut]
    pages: list[ColoringPageOut]
    cover: ColoringCoverOut
    exports: list[ExportOut]

    @classmethod
    def of(cls, book: Book, exports: list[ExportOut]) -> BookOut:
        preset = book.preset
        return cls(
            id=book.id,
            title=book.title,
            category=book.category,
            preset_id=preset.id,
            preset_name=preset.name,
            page_layout=book.page_layout,
            caption_enabled=book.caption_enabled,
            context_prompt=book.context_prompt,
            premise=book.story_premise,
            synopsis=book.story_synopsis,
            briefing_ready=book.briefing is not None,
            anchor_revision_id=book.identity.anchor_revision_id,
            anchor_detail_level=book.anchor_detail_level,
            anchor_references=AnchorReferencesOut.of(book),
            book_review=BookReviewOut.of(book),
            bible=book.identity.bible,
            characters=[CharacterOut.of(c) for c in book.characters],
            pages=[ColoringPageOut.of(p) for p in book.pages],
            cover=ColoringCoverOut(
                title=book.cover.title,
                prompt=book.cover.prompt,
                status=book.cover.status,
                error=book.cover.error,
                revision_id=book.cover.revision_id,
                updated_at=book.cover.updated_at,
            ),
            exports=exports,
        )


# -- helpers -------------------------------------------------------------------------
def _store(runtime: RuntimeDep, ws: WorkspaceDep, publication_id: str) -> BookStore:
    return BookStore(runtime, ws, publication_id)


def _exports(store: BookStore) -> list[ExportOut]:
    with store.services() as sv:
        pairs = sv.assets.latest_by_publication(store.ws, store.publication_id, MediaType.DOCUMENT)
    return [
        ExportOut(name=a.name, revision_id=r.id, byte_size=r.byte_size, created_at=r.created_at)
        for a, r in pairs
    ]


def _view(store: BookStore, book: Book | None = None) -> BookOut:
    return BookOut.of(book or store.load(), _exports(store))


async def _read_image(file: UploadFile) -> bytes:
    data = await file.read(_MAX_IMAGE + 1)
    if len(data) > _MAX_IMAGE:
        raise InvalidInputError("Imagem grande demais (máx. 15 MB)")
    if not data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"RIFF")):
        raise InvalidInputError("Envie uma imagem PNG, JPEG ou WEBP")
    return data


def _to_png(data: bytes) -> Any:
    import io

    from PIL import Image

    img = Image.open(io.BytesIO(data))
    img.load()
    return img.convert("RGB")


# -- catalog -------------------------------------------------------------------------
@catalog.get(
    "/layout-presets/{category}/{name}",
    response_class=FileResponse,
    operation_id="getColoringLayoutPreset",
)
def layout_preset_image(category: str, name: str) -> FileResponse:
    """One of the plugin's sample pages (only files listed in its folder are served)."""
    path = pipeline.layout_preset_path(f"{category}/{name}")
    if path is None:
        raise NotFoundError("Página de exemplo não encontrada")
    return FileResponse(path, headers={"Cache-Control": "public, max-age=86400"})


class PresetOut(BaseModel):
    id: str
    name: str
    category: str
    tagline: str
    description: str
    page_size: str


class CategoryOut(BaseModel):
    id: str
    name: str
    description: str


@catalog.get("/presets", response_model=list[PresetOut], operation_id="listColoringPresets")
def list_presets() -> list[PresetOut]:
    return [
        PresetOut(
            id=p.id,
            name=p.name,
            category=p.category,
            tagline=p.tagline,
            description=p.description,
            page_size=p.page_size,
        )
        for p in builtin_presets()
    ]


@catalog.get("/categories", response_model=list[CategoryOut], operation_id="listColoringCategories")
def list_categories() -> list[CategoryOut]:
    return [
        CategoryOut(id=c["id"], name=c["name"], description=c.get("description", ""))
        for c in CATEGORY_META
    ]


# -- book ----------------------------------------------------------------------------
@router.get("", response_model=BookOut, operation_id="getColoringBook")
def get_book(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> BookOut:
    return _view(_store(runtime, ws, publication_id))


ColoringJob = Literal[
    "autopilot",
    "bible",
    "concept",
    "blueprint",
    "anchor",
    "sheet",
    "page",
    "pages",
    "page_edit",
    "review",
    "cover",
    "finishing",
    "export",
]


class JobIn(BaseModel):
    payload: dict[str, Any] = Field(default_factory=dict)


class JobRef(BaseModel):
    id: str
    type: str
    status: str


@router.post("/jobs/{job}", response_model=JobRef, status_code=201, operation_id="startColoringJob")
def start_job(
    publication_id: str,
    job: ColoringJob,
    body: JobIn,
    ws: WorkspaceDep,
    jobs: JobsDep,
    runtime: RuntimeDep,
) -> JobRef:
    _store(runtime, ws, publication_id).load()  # 404 / wrong kind before enqueueing
    created = jobs.enqueue(ws, f"coloring.{job}", body.payload, publication_id)
    return JobRef(id=created.id, type=created.type, status=created.status.value)


# -- pages ---------------------------------------------------------------------------
class PagePatch(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    prompt: str | None = Field(default=None, max_length=4000)
    caption_text: str | None = Field(default=None, max_length=600)
    character_ids: list[str] | None = None


@router.patch("/pages/{page_id}", response_model=ColoringPageOut, operation_id="patchColoringPage")
def patch_page(
    publication_id: str, page_id: str, body: PagePatch, ws: WorkspaceDep, runtime: RuntimeDep
) -> ColoringPageOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)
    if body.title is not None:
        page.title = body.title.strip()
    if body.prompt is not None:
        page.prompt = body.prompt.strip()
    if body.caption_text is not None:
        if body.caption_text.strip() != page.caption_text:
            page.review = None  # the expected text changed: the old review no longer applies
        page.caption_text = body.caption_text.strip()
    if body.character_ids is not None:
        own = {c.id for c in book.characters}
        page.character_ids = [cid for cid in body.character_ids if cid in own]
    store.save_page(page)
    return ColoringPageOut.of(page)


class NewPageIn(BaseModel):
    prompt: str = Field(default="", max_length=4000)
    title: str = Field(default="", max_length=200)


class OutlinePageIn(BaseModel):
    title: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=4000)
    caption_text: str = Field(default="", max_length=600)
    character_ids: list[str] | None = None


class OutlinePutIn(BaseModel):
    pages: list[OutlinePageIn] = Field(default_factory=list, max_length=200)


@router.put("/outline", response_model=BookOut, operation_id="putColoringOutline")
def put_outline(
    publication_id: str, body: OutlinePutIn, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    """Replaces or updates the coloring book's script pages from the manual editor."""
    store = _store(runtime, ws, publication_id)
    book = store.load()
    own_chars = {c.id for c in book.characters}
    existing = list(book.pages)

    for idx, item in enumerate(body.pages):
        char_ids = (
            [cid for cid in item.character_ids if cid in own_chars]
            if item.character_ids is not None
            else None
        )
        if idx < len(existing):
            page = existing[idx]
            page.index = idx + 1
            page.title = item.title.strip()
            page.prompt = item.prompt.strip()
            page.caption_text = item.caption_text.strip()
            if char_ids is not None:
                page.character_ids = char_ids
            store.save_page(page)
        else:
            state = PageState(
                id="",
                index=idx + 1,
                title=item.title.strip(),
                prompt=item.prompt.strip(),
                caption_text=item.caption_text.strip(),
                character_ids=char_ids or [],
            )
            with store.services() as sv:
                sv.publications.add_page(ws, book.body_section_id, "illustration", state.data())

    if len(existing) > len(body.pages):
        with store.services() as sv:
            for extra in existing[len(body.pages) :]:
                sv.publications.delete_page(ws, extra.id)

    return _view(store)


@router.post("/pages", response_model=BookOut, status_code=201, operation_id="addColoringPage")
def add_page(
    publication_id: str, body: NewPageIn, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    state = PageState(
        id="", index=len(book.pages) + 1, prompt=body.prompt.strip(), title=body.title.strip()
    )
    with store.services() as sv:
        sv.publications.add_page(ws, book.body_section_id, "illustration", state.data())
    return _view(store)


@router.delete("/pages/{page_id}", response_model=BookOut, operation_id="deleteColoringPage")
def delete_page(
    publication_id: str, page_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    store = _store(runtime, ws, publication_id)
    store.load().page(page_id)
    with store.services() as sv:
        sv.publications.delete_page(ws, page_id)
    return _view(store)


@router.post(
    "/pages/{page_id}/thicken", response_model=ColoringPageOut, operation_id="thickenColoringPage"
)
async def thicken_page(
    publication_id: str, page_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> ColoringPageOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)
    await anyio.to_thread.run_sync(pipeline.thicken_page, store, book, page)
    return ColoringPageOut.of(page)


@router.post(
    "/pages/{page_id}/reprocess",
    response_model=ColoringPageOut,
    operation_id="reprocessColoringPage",
)
async def reprocess_page(
    publication_id: str, page_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> ColoringPageOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)
    if not await anyio.to_thread.run_sync(pipeline.reprocess_page, store, book, page):
        raise InvalidInputError("Esta página ainda não tem a imagem original do modelo")
    return ColoringPageOut.of(page)


# -- characters ----------------------------------------------------------------------
class CharacterIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=600)


class CharacterPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=600)


@router.post(
    "/characters", response_model=CharacterOut, status_code=201, operation_id="addColoringCharacter"
)
def add_character(
    publication_id: str, body: CharacterIn, ws: WorkspaceDep, runtime: RuntimeDep
) -> CharacterOut:
    store = _store(runtime, ws, publication_id)
    store.load()
    with store.services() as sv:
        created = sv.identity.add_character(ws, publication_id, body.name, body.description)
    return CharacterOut.of(BookCharacter.of(created))


@router.patch(
    "/characters/{character_id}", response_model=CharacterOut, operation_id="patchColoringCharacter"
)
def patch_character(
    publication_id: str,
    character_id: str,
    body: CharacterPatch,
    ws: WorkspaceDep,
    runtime: RuntimeDep,
) -> CharacterOut:
    store = _store(runtime, ws, publication_id)
    char = store.load().character(character_id)
    if body.name is not None:
        char.name = body.name.strip()
    if body.description is not None:
        char.description = body.description.strip()
    store.save_character(char)  # the design/sheet become stale when name or description change
    return CharacterOut.of(char)


@router.delete(
    "/characters/{character_id}", response_model=BookOut, operation_id="deleteColoringCharacter"
)
def delete_character(
    publication_id: str, character_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    book.character(character_id)
    with store.services() as sv:
        sv.identity.remove_character(ws, publication_id, character_id)
    for page in book.pages:
        if character_id in page.character_ids:
            page.character_ids = [c for c in page.character_ids if c != character_id]
            store.save_page(page)
    return _view(store)


@router.post(
    "/characters/{character_id}/reference",
    response_model=CharacterOut,
    operation_id="uploadCharacterReference",
)
async def upload_character_reference(
    publication_id: str,
    character_id: str,
    ws: WorkspaceDep,
    runtime: RuntimeDep,
    image: Annotated[UploadFile, File()],
) -> CharacterOut:
    """Image the author provides as the character's identity reference (used by its sheet)."""
    store = _store(runtime, ws, publication_id)
    char = store.load().character(character_id)
    data = await _read_image(image)
    _, revision = store.put_png(
        _to_png(data), f"reference-{char.name}", pipeline.provenance_upload(), None
    )
    char.upload_revision_id = revision
    char.sheet_source = "stale"  # forces a new sheet that follows the reference
    store.save_character(char)
    return CharacterOut.of(char)


# -- bible, anchor, cover ------------------------------------------------------------
class BibleIn(BaseModel):
    bible: dict[str, Any] | None


@router.put("/bible", response_model=BookOut, operation_id="setColoringBible")
def set_bible(publication_id: str, body: BibleIn, ws: WorkspaceDep, runtime: RuntimeDep) -> BookOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    bible = StoryBible.model_validate(body.bible) if body.bible is not None else None
    store.save_bible(book, bible)
    return _view(store, book)


@router.post("/anchor", response_model=BookOut, operation_id="uploadColoringAnchor")
async def upload_anchor(
    publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep, image: Annotated[UploadFile, File()]
) -> BookOut:
    """Uses an uploaded drawing (cleaned to line art) as the book's style anchor."""
    store = _store(runtime, ws, publication_id)
    book = store.load()
    data = await _read_image(image)
    line_art = await anyio.to_thread.run_sync(pipeline.upload_as_anchor_image, book, _to_png(data))
    asset = (
        store.asset_of(book.identity.anchor_revision_id)
        if book.identity.anchor_revision_id
        else None
    )
    _, revision = store.put_png(line_art, "style-anchor", pipeline.provenance_upload(), asset)
    store.set_anchor(book, revision)
    return _view(store, book)


@router.post(
    "/anchor/from-page/{page_id}", response_model=BookOut, operation_id="useColoringPageAsAnchor"
)
def page_as_anchor(
    publication_id: str, page_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    page = book.page(page_id)
    if page.art_revision_id is None:
        raise InvalidInputError("Esta página ainda não tem ilustração")
    store.set_anchor(book, page.art_revision_id)
    return _view(store, book)


class AnchorReferencesIn(BaseModel):
    presets: list[str] = Field(default_factory=list, max_length=20)
    uploads: list[str] = Field(default_factory=list, max_length=20)


@router.put(
    "/anchor/references", response_model=BookOut, operation_id="setColoringAnchorReferences"
)
def set_anchor_references(
    publication_id: str, body: AnchorReferencesIn, ws: WorkspaceDep, runtime: RuntimeDep
) -> BookOut:
    """Chooses which sample pages and uploads guide the next anchor (uploads can only shrink)."""
    store = _store(runtime, ws, publication_id)
    book = store.load()
    available = set(pipeline.layout_presets(book.category))
    own = pipeline.anchor_upload_ids(book)
    store.save_story(
        book,
        anchor_presets=[k for k in body.presets if k in available],
        anchor_uploads=[r for r in own if r in body.uploads],
    )
    return _view(store, book)


@router.post(
    "/anchor/references", response_model=BookOut, operation_id="addColoringAnchorReferences"
)
async def add_anchor_references(
    publication_id: str,
    ws: WorkspaceDep,
    runtime: RuntimeDep,
    images: Annotated[list[UploadFile], File()],
) -> BookOut:
    """Adds the author's own reference images (kept as sent, converted to PNG)."""
    store = _store(runtime, ws, publication_id)
    book = store.load()
    uploads = pipeline.anchor_upload_ids(book)
    if len(uploads) + len(images) > 10:
        raise InvalidInputError("Use no máximo 10 imagens de referência próprias")
    for image in images:
        data = await _read_image(image)
        _, revision = store.put_png(_to_png(data), "anchor-reference", pipeline.provenance_upload())
        uploads.append(revision)
    store.save_story(book, anchor_uploads=uploads)
    return _view(store, book)


@router.delete("/anchor", response_model=BookOut, operation_id="clearColoringAnchor")
def clear_anchor(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> BookOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    store.set_anchor(book, None)
    return _view(store, book)


class CoverIn(BaseModel):
    title: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=2000)


@router.put("/cover", response_model=ColoringCoverOut, operation_id="setColoringCover")
def set_cover(
    publication_id: str, body: CoverIn, ws: WorkspaceDep, runtime: RuntimeDep
) -> ColoringCoverOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    book.cover.title = body.title.strip()
    book.cover.prompt = body.prompt.strip()
    store.save_cover(book.cover)
    c = book.cover
    return ColoringCoverOut(
        title=c.title,
        prompt=c.prompt,
        status=c.status,
        error=c.error,
        revision_id=c.revision_id,
        updated_at=c.updated_at,
    )


# -- review & export -----------------------------------------------------------------
@router.get("/reading", response_model=reports.ReadingReport, operation_id="getColoringReading")
def reading(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> reports.ReadingReport:
    return reports.reading_report(_store(runtime, ws, publication_id).load())


@router.get("/lines", response_model=reports.LineReport, operation_id="getColoringLines")
def lines(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> reports.LineReport:
    return reports.line_report(_store(runtime, ws, publication_id).load())


@router.get("/preflight", response_model=export.Preflight, operation_id="getColoringPreflight")
async def preflight(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> export.Preflight:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    return await anyio.to_thread.run_sync(export.preflight, store, book, runtime.pdfx)


class MatterOut(BaseModel):
    version: str
    front: int
    back: int


def _matter(
    runtime: RuntimeDep, ws: WorkspaceDep, publication_id: str
) -> tuple[list[bytes], list[bytes]]:
    return export.matter_preview(_store(runtime, ws, publication_id).load())


@router.get("/matter", response_model=MatterOut, operation_id="getColoringMatter")
async def matter(publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep) -> MatterOut:
    """How many front/back pages surround the illustrations (the reader shows them too)."""
    front, back = await anyio.to_thread.run_sync(_matter, runtime, ws, publication_id)
    digest = hashlib.sha1(b"".join([*front, *back])).hexdigest()[:12]
    return MatterOut(version=digest, front=len(front), back=len(back))


@router.get(
    "/matter/{side}/{index}",
    response_class=Response,
    responses={200: {"content": {"image/png": {}}}},
    operation_id="getColoringMatterPage",
)
async def matter_page(
    publication_id: str,
    side: Literal["front", "back"],
    index: int,
    ws: WorkspaceDep,
    runtime: RuntimeDep,
) -> Response:
    front, back = await anyio.to_thread.run_sync(_matter, runtime, ws, publication_id)
    pages = front if side == "front" else back
    if not 0 <= index < len(pages):
        raise NotFoundError("Página não encontrada")
    return Response(pages[index], media_type="image/png", headers={"Cache-Control": "no-cache"})


@router.get(
    "/cover-geometry",
    response_model=export.PublishGeometryOut,
    operation_id="getColoringCoverGeometry",
)
async def cover_geometry(
    publication_id: str, ws: WorkspaceDep, runtime: RuntimeDep
) -> export.PublishGeometryOut:
    store = _store(runtime, ws, publication_id)
    book = store.load()
    return await anyio.to_thread.run_sync(export.geometry, store, book, runtime.pdfx)
