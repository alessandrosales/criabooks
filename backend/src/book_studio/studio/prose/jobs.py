"""Worker job handlers for conventional prose books (``prose_book``)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.print_export import ExportWhat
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
    what: ExportWhat | None = None
    pdfx: bool = False


class ConceptPayload(BaseModel):
    redo: bool = False
    outline: bool = True


class ChapterEditPayload(BaseModel):
    chapter_id: str
    instruction: str = Field(min_length=2, max_length=1200)


class ReviewPayload(BaseModel):
    chapter_ids: list[str] | None = None


class _Handler:
    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class OutlineHandler(_Handler):
    payload_schema = OutlinePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, OutlinePayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Montando o sumário…", focus="outline")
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
        ctx.checkpoint(0.2, f"Escrevendo {ch.title}…", focus=f"chapter:{ch.id}")
        pipeline.draft_chapter(store, book, ch)
        return {"chapter_id": ch.id}


class NoPayload(BaseModel):
    pass


class BibleHandler(_Handler):
    payload_schema = NoPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Escrevendo o conceito e as regras…", focus="bible")
        bible = pipeline.generate_bible(store, store.load())
        return {"characters": len(bible.characters)}


class ConceptHandler(_Handler):
    """The whole guide: concept and rules → cast → chapter outline."""

    payload_schema = ConceptPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ConceptPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if payload.redo or book.bible is None:
            ctx.checkpoint(0.15, "Escrevendo o conceito e as regras…", focus="bible")
            bible = pipeline.generate_bible(store, book)
            store.save_bible(bible.model_copy(update={"locked": True}))
            book = store.load()
        added = 0
        if book.with_cast:
            ctx.checkpoint(0.5, "Montando o elenco…", focus="cast")
            added = pipeline.sync_cast(store, book)
            book = store.load()
        outline = "kept"
        has_text = any(c.body.strip() for c in book.chapters)
        if payload.outline and (not book.chapters or (payload.redo and not has_text)):
            ctx.checkpoint(0.75, "Escrevendo o sumário…", focus="outline")
            pipeline.build_outline(store, book)
            outline = "written"
        return {"characters": added, "outline": outline}


class ChapterEditHandler(_Handler):
    payload_schema = ChapterEditPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ChapterEditPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ch = book.chapter(payload.chapter_id)
        ctx.checkpoint(0.2, f"Ajustando {ch.title}…", focus=f"chapter:{ch.id}")
        pipeline.edit_chapter(store, book, ch, payload.instruction)
        return {"chapter_id": ch.id}


class ReviewHandler(_Handler):
    """AI review of the written chapters."""

    payload_schema = ReviewPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ReviewPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        state = dict(ctx.state)
        finished: list[str] = list(state.get("finished", []))
        wanted = payload.chapter_ids
        targets = [
            c
            for c in book.chapters
            if c.body.strip() and (wanted is None or c.id in wanted) and c.id not in finished
        ]
        total = len(targets) + len(finished)
        issues = failures = 0
        for ch in targets:
            ctx.checkpoint(
                len(finished) / max(1, total),
                f"Revisando {ch.title}…",
                state,
                focus=f"chapter:{ch.id}",
            )
            try:
                review = pipeline.review_chapter(store, book, ch)
                issues += 0 if review["ok"] else 1
            except Exception as exc:
                failures += 1
                ch.review = {"error": str(exc)}
                store.save_chapter(ch)
            finished.append(ch.id)
            state["finished"] = finished
        if targets and failures == len(targets):
            raise RuntimeError("A revisão falhou em todos os capítulos; veja o erro em cada um")
        return {"chapters": len(finished), "issues": issues, "failures": failures}


class CoverHandler(_Handler):
    payload_schema = NoPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Criando a capa…", focus="cover")
        pipeline.render_cover(store, store.load())
        return None


class ExportHandler(_Handler):
    payload_schema = ExportPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ExportPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        pdfx = self.runtime.pdfx if payload.pdfx else None
        ctx.checkpoint(0.2, f"Exportando livro ({payload.what or payload.channel})…")
        if payload.what == "cover":
            rev_id = pipeline.export_cover(store, book, pdfx=pdfx)
            return {"revision_id": rev_id, "what": "cover"}
        rev_id = pipeline.export_prose(
            store,
            book,
            channel=payload.channel,
            what=payload.what,
            pdfx=pdfx,
        )
        return {"revision_id": rev_id, "channel": payload.channel, "what": payload.what or "book"}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("prose.outline", OutlineHandler(runtime), "Sumário do livro"),
        ("prose.bible", BibleHandler(runtime), "Conceito e regras do livro"),
        ("prose.concept", ConceptHandler(runtime), "Guia (conceito, elenco e sumário)"),
        ("prose.chapter", ChapterHandler(runtime), "Criação de rascunho"),
        ("prose.chapter_edit", ChapterEditHandler(runtime), "Ajuste de texto"),
        ("prose.review", ReviewHandler(runtime), "Revisão do texto"),
        ("prose.cover", CoverHandler(runtime), "Capa"),
        ("prose.export", ExportHandler(runtime), "Exportação (PDF / EPUB reflowable)"),
    ):
        registry.register(job_type, handler, description)
