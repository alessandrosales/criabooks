"""HTTP API for the conventional prose book studio (``/api/prose/{publication_id}``)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from book_studio.assets.application.service import MediaType
from book_studio.shared.clock import utcnow
from book_studio.studio.prose import pipeline
from book_studio.studio.prose.book import ChapterState, ProseStore
from book_studio.web.deps import JobsDep, RuntimeDep, WorkspaceDep
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/prose/{publication_id}", tags=["prose"], responses=ERROR_RESPONSES)


class ChapterOut(BaseModel):
    id: str
    index: int
    title: str
    summary: str
    body: str
    word_count: int
    figure_caption: str
    figure_alt: str
    figure_revision_id: str | None
    status: str
    updated_at: datetime | None

    @classmethod
    def of(cls, c: ChapterState) -> ChapterOut:
        return cls(
            id=c.id,
            index=c.index,
            title=c.title,
            summary=c.summary,
            body=c.body,
            word_count=c.word_count,
            figure_caption=c.figure_caption,
            figure_alt=c.figure_alt,
            figure_revision_id=c.figure_revision_id,
            status=c.status,
            updated_at=c.updated_at,
        )


class ProseExportOut(BaseModel):
    name: str
    revision_id: str
    byte_size: int
    created_at: datetime


class ProseReviewOut(BaseModel):
    chapters: int
    completed_chapters: int
    total_words: int
    issues: list[str]
    ok: bool


class ProseBookOut(BaseModel):
    id: str
    title: str
    language: str
    briefing_ready: bool
    chapters: list[ChapterOut]
    review: ProseReviewOut
    exports: list[ProseExportOut]


class ChapterCreateIn(BaseModel):
    title: str = Field(default="", max_length=200)
    summary: str = Field(default="", max_length=1000)


class ChapterPatchIn(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    summary: str | None = Field(default=None, max_length=1000)
    body: str | None = None
    figure_caption: str | None = Field(default=None, max_length=300)
    figure_alt: str | None = Field(default=None, max_length=300)


def _book_out(store: ProseStore) -> ProseBookOut:
    book = store.load()
    with store.services() as sv:
        docs = sv.assets.latest_by_publication(store.ws, store.publication_id, MediaType.DOCUMENT)
    exports = [
        ProseExportOut(
            name=a.name, revision_id=r.id, byte_size=r.byte_size, created_at=r.created_at
        )
        for a, r in docs
    ]
    return ProseBookOut(
        id=book.id,
        title=book.title,
        language=book.language,
        briefing_ready=book.briefing is not None,
        chapters=[ChapterOut.of(c) for c in book.chapters],
        review=ProseReviewOut(**pipeline.review_prose(book)),
        exports=exports,
    )


@router.get("", response_model=ProseBookOut, operation_id="get_prose_book")
def get_prose_book(publication_id: str, runtime: RuntimeDep, ws: WorkspaceDep) -> ProseBookOut:
    return _book_out(ProseStore(runtime, ws, publication_id))


@router.post("/chapters", response_model=ChapterOut, operation_id="add_prose_chapter")
def add_prose_chapter(
    publication_id: str, body: ChapterCreateIn, runtime: RuntimeDep, ws: WorkspaceDep
) -> ChapterOut:
    store = ProseStore(runtime, ws, publication_id)
    book = store.load()
    idx = len(book.chapters) + 1
    ch = ChapterState(
        id="",
        index=idx,
        title=body.title.strip() or f"Capítulo {idx}",
        summary=body.summary.strip(),
        status="pending",
        updated_at=utcnow(),
    )
    created = store.add_chapter(book, ch)
    return ChapterOut.of(created)


@router.patch(
    "/chapters/{chapter_id}", response_model=ChapterOut, operation_id="update_prose_chapter"
)
def update_prose_chapter(
    publication_id: str,
    chapter_id: str,
    body: ChapterPatchIn,
    runtime: RuntimeDep,
    ws: WorkspaceDep,
) -> ChapterOut:
    store = ProseStore(runtime, ws, publication_id)
    book = store.load()
    ch = book.chapter(chapter_id)
    if body.title is not None:
        ch.title = body.title.strip()
    if body.summary is not None:
        ch.summary = body.summary.strip()
    if body.body is not None:
        ch.body = body.body
    if body.figure_caption is not None:
        ch.figure_caption = body.figure_caption.strip()
    if body.figure_alt is not None:
        ch.figure_alt = body.figure_alt.strip()
    ch.status = "done" if ch.word_count > 0 else "pending"
    ch.updated_at = utcnow()
    store.save_chapter(ch)
    return ChapterOut.of(ch)


@router.delete("/chapters/{chapter_id}", status_code=204, operation_id="delete_prose_chapter")
def delete_prose_chapter(
    publication_id: str, chapter_id: str, runtime: RuntimeDep, ws: WorkspaceDep
) -> None:
    store = ProseStore(runtime, ws, publication_id)
    book = store.load()
    book.chapter(chapter_id)
    store.delete_chapter(chapter_id)


@router.post("/jobs/{job}", operation_id="enqueue_prose_job")
def enqueue_prose_job(
    publication_id: str,
    job: Literal["outline", "chapter", "export"],
    payload: dict[str, Any] | None,
    runtime: RuntimeDep,
    jobs: JobsDep,
    ws: WorkspaceDep,
) -> dict[str, str]:
    ProseStore(runtime, ws, publication_id).load()
    created = jobs.enqueue(ws, f"prose.{job}", payload or {}, publication_id=publication_id)
    return {"id": created.id, "type": created.type}
