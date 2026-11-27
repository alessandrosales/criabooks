"""Worker job handlers for conventional prose books (``prose_book``)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.prose import pipeline
from book_studio.studio.prose.book import ProseStore


def _store(runtime: Runtime, ctx: JobContext) -> ProseStore:
    if ctx.publication_id is None:
        raise InvalidInputError("job sem publicação")
    return ProseStore(runtime, ctx.workspace_id, ctx.publication_id)


class OutlinePayload(BaseModel):
    count: int | None = Field(default=None, ge=1, le=120)
    use_llm: bool = True


class ChapterPayload(BaseModel):
    chapter_id: str


class ExportPayload(BaseModel):
    channel: Literal["pdf", "epub_reflow"] = "pdf"


class _Handler:
    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class OutlineHandler(_Handler):
    payload_schema = OutlinePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, OutlinePayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Montando sumário dos capítulos…")
        chs = pipeline.build_outline(
            store, store.load(), count=payload.count, use_llm=payload.use_llm
        )
        return {"chapters": len(chs)}


class ChapterHandler(_Handler):
    payload_schema = ChapterPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ChapterPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ch = book.chapter(payload.chapter_id)
        ctx.checkpoint(0.2, f"Escrevendo {ch.title}…")
        pipeline.draft_chapter(store, book, ch)
        return {"chapter_id": ch.id}


class ExportHandler(_Handler):
    payload_schema = ExportPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ExportPayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.2, f"Exportando livro ({payload.channel})…")
        rev_id = pipeline.export_prose(store, store.load(), channel=payload.channel)
        return {"revision_id": rev_id, "channel": payload.channel}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("prose.outline", OutlineHandler(runtime), "Sumário do livro"),
        ("prose.chapter", ChapterHandler(runtime), "Rascunho de capítulo"),
        ("prose.export", ExportHandler(runtime), "Exportação (PDF / EPUB reflowable)"),
    ):
        registry.register(job_type, handler, description)
