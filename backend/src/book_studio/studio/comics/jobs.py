"""Worker job handlers for comics (``manga``, ``webtoon``, ``comic``)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.comics import pipeline
from book_studio.studio.comics.book import ComicStore


def _store(runtime: Runtime, ctx: JobContext) -> ComicStore:
    if ctx.publication_id is None:
        raise InvalidInputError("job sem publicação")
    return ComicStore(runtime, ctx.workspace_id, ctx.publication_id)


class ScriptPayload(BaseModel):
    pages: int | None = Field(default=None, ge=1, le=250)
    use_llm: bool = True


class NoPayload(BaseModel):
    pass


class SheetPayload(BaseModel):
    character_id: str


class PagePayload(BaseModel):
    page_id: str
    use_ai: bool = True


class PagesPayload(BaseModel):
    only_pending: bool = True
    use_ai: bool = True


class ExportPayload(BaseModel):
    channel: Literal["pdf", "epub_fxl", "webtoon_strip"] = "pdf"


class _Handler:
    payload_schema: type[BaseModel] = NoPayload

    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class ScriptHandler(_Handler):
    payload_schema = ScriptPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ScriptPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.15, "Decupando roteiro em painéis e balões…")
        pages = pipeline.build_script(store, book, pages=payload.pages, use_llm=payload.use_llm)
        return {"pages": len(pages)}


class AnchorHandler(_Handler):
    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Gerando âncora visual…")
        rev_id = pipeline.generate_anchor(store, store.load())
        return {"revision_id": rev_id}


class SheetHandler(_Handler):
    payload_schema = SheetPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, SheetPayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Gerando character sheet…")
        rev_id = pipeline.generate_character_sheet(store, store.load(), payload.character_id)
        return {"revision_id": rev_id}


class PageHandler(_Handler):
    payload_schema = PagePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.15, f"Compondo página {page.index}…")
        pipeline.render_comic_page(store, book, page, use_ai=payload.use_ai)
        return {"page_id": page.id}


class PagesHandler(_Handler):
    payload_schema = PagesPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagesPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if not book.pages:
            ctx.checkpoint(0.05, "Criando roteiro inicial…")
            pipeline.build_script(store, book, use_llm=False)
        state = dict(ctx.state)
        finished: list[str] = list(state.get("finished", []))
        targets = [
            p
            for p in book.pages
            if (not payload.only_pending or p.status in {"pending", "error"})
            and p.id not in finished
        ]
        total = len(targets) + len(finished)
        for page in targets:
            ctx.checkpoint(
                len(finished) / max(1, total),
                f"Compondo página {page.index} de {len(book.pages)}…",
                state,
            )
            pipeline.render_comic_page(store, book, page, use_ai=payload.use_ai)
            finished.append(page.id)
            state["finished"] = finished
        return {"pages": len(finished)}


class ExportHandler(_Handler):
    payload_schema = ExportPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ExportPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.2, f"Exportando ({payload.channel})…")
        rev_id = pipeline.export_comic(store, book, channel=payload.channel)
        return {"revision_id": rev_id, "channel": payload.channel}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("comics.script", ScriptHandler(runtime), "Roteiro e decupagem em painéis"),
        ("comics.anchor", AnchorHandler(runtime), "Âncora de estilo do quadrinho"),
        ("comics.sheet", SheetHandler(runtime), "Character sheet do elenco"),
        ("comics.page", PageHandler(runtime), "Composição de uma página"),
        ("comics.pages", PagesHandler(runtime), "Composição das páginas"),
        ("comics.export", ExportHandler(runtime), "Exportação (PDF / EPUB FXL / Webtoon)"),
    ):
        registry.register(job_type, handler, description)
