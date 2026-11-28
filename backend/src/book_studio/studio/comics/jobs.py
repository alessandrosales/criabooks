"""Worker job handlers for comics (``manga``, ``webtoon``, ``comic``, ``picture_book``)."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.kinds.plugins._illustrated.identity import DetailLevel
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.comics import pipeline
from book_studio.studio.comics.book import ComicStore
from book_studio.studio.print_export import ExportWhat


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
    page_ids: list[str] | None = None


class ConceptPayload(BaseModel):
    redo: bool = False
    outline: bool = True
    detail_level: DetailLevel | None = None


class AnchorPayload(BaseModel):
    detail_level: DetailLevel | None = None


class PageEditPayload(BaseModel):
    page_id: str
    instruction: str = Field(min_length=2, max_length=1200)
    panel: int | None = Field(default=None, ge=1, le=12)


class ReviewPayload(BaseModel):
    page_ids: list[str] | None = None


class ExportPayload(BaseModel):
    channel: Literal["pdf", "epub_fxl", "webtoon_strip"] = "pdf"
    what: ExportWhat | None = None
    pdfx: bool = False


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
        ctx.checkpoint(0.15, "Decupando roteiro em painéis e balões…", focus="outline")
        pages = pipeline.build_script(store, book, pages=payload.pages, use_llm=payload.use_llm)
        return {"pages": len(pages)}


class BibleHandler(_Handler):
    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Escrevendo o conceito e as regras…", focus="bible")
        bible = pipeline.generate_bible(store, store.load())
        return {"characters": len(bible.characters)}


class ConceptHandler(_Handler):
    """The whole story guide: anchor → concept and rules → cast and sheets → script."""

    payload_schema = ConceptPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ConceptPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        state = dict(ctx.state)

        if not state.get("anchor") and (payload.redo or book.identity.anchor_revision_id is None):
            ctx.checkpoint(0.05, "Gerando a âncora visual…", state, focus="anchor")
            pipeline.generate_anchor(store, book, detail_level=payload.detail_level)
            book = store.load()
        state["anchor"] = True

        if not state.get("bible") and (payload.redo or book.bible is None):
            ctx.checkpoint(0.25, "Escrevendo o conceito e as regras…", state, focus="bible")
            bible = pipeline.generate_bible(store, book)
            store.save_bible(bible.model_copy(update={"locked": True}))
            book = store.load()
        state["bible"] = True

        if not state.get("cast"):
            ctx.checkpoint(0.4, "Montando o elenco…", state, focus="cast")
            pipeline.sync_cast(store, book)
            book = store.load()
        state["cast"] = True

        finished: list[str] = list(state.get("sheets", []))
        targets = [
            c
            for c in book.identity.characters
            if c.id not in finished and (payload.redo or not c.sheet_revision_id)
        ]
        total = len(targets) + len(finished)
        for char in targets:
            ctx.checkpoint(
                0.45 + 0.4 * len(finished) / max(1, total),
                f"Gerando character sheet ({len(finished) + 1}/{total}): {char.name}…",
                state,
                focus=f"character:{char.id}",
            )
            pipeline.generate_character_sheet(store, store.load(), char.id)
            finished.append(char.id)
            state["sheets"] = finished

        outline = "kept"
        has_art = any(p.art_revision_id for p in book.pages)
        if (
            payload.outline
            and not state.get("outline")
            and (not book.pages or (payload.redo and not has_art))
        ):
            ctx.checkpoint(0.9, "Escrevendo o roteiro…", state, focus="outline")
            pipeline.build_script(store, store.load())
            outline = "written"
        state["outline"] = True
        return {"sheets": len(finished), "outline": outline}


class PageEditHandler(_Handler):
    """Changes one page keeping its current panels as the anchor."""

    payload_schema = PageEditPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PageEditPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.1, f"Ajustando a página {page.index}…", focus=f"page:{page.id}")
        pipeline.edit_comic_page(store, book, page, payload.instruction, panel=payload.panel)
        return {"page_id": page.id}


class ReviewHandler(_Handler):
    """AI review of the composed pages: lettering, deformations and style vs. the Kind."""

    payload_schema = ReviewPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ReviewPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        state = dict(ctx.state)
        finished: list[str] = list(state.get("finished", []))
        wanted = payload.page_ids
        targets = [
            p
            for p in book.pages
            if p.art_revision_id and (wanted is None or p.id in wanted) and p.id not in finished
        ]
        total = len(targets) + len(finished)
        issues = failures = 0
        for page in targets:
            ctx.checkpoint(
                len(finished) / max(1, total),
                f"Revisando a página {page.index}…",
                state,
                focus=f"page:{page.id}",
            )
            try:
                review = pipeline.review_comic_page(store, book, page)
                issues += 0 if review["ok"] else 1
            except Exception as exc:
                failures += 1
                page.review = {"revision_id": page.art_revision_id, "error": str(exc)}
                store.save_page(page)
            finished.append(page.id)
            state["finished"] = finished
        if targets and failures == len(targets):
            raise RuntimeError("A revisão falhou em todas as páginas; veja o erro em cada página")
        return {"pages": len(finished), "issues": issues, "failures": failures}


class AnchorHandler(_Handler):
    payload_schema = AnchorPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, AnchorPayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Gerando âncora visual…", focus="anchor")
        rev_id = pipeline.generate_anchor(store, store.load(), detail_level=payload.detail_level)
        return {"revision_id": rev_id}


class SheetHandler(_Handler):
    payload_schema = SheetPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, SheetPayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Gerando character sheet…", focus=f"character:{payload.character_id}")
        rev_id = pipeline.generate_character_sheet(store, store.load(), payload.character_id)
        return {"revision_id": rev_id}


class _PanelProgress:
    """Reports panel-level progress of a page job, with real percentages and ETAs.

    ``state["progress"]`` carries the numbers the UI shows: panels done/total of the page being
    drawn and the estimated seconds left for that page and for the whole job (extrapolated
    from the time this run took per finished panel).
    """

    def __init__(
        self, ctx: JobContext, state: dict[str, Any], total_panels: int, base_done: int = 0
    ) -> None:
        self._ctx = ctx
        self._state = state
        self._total = max(1, total_panels)
        self._start_done = base_done
        self._t0 = time.monotonic()

    def for_page(self, page: Any, base_done: int, pages: int) -> Callable[[int, int], None]:
        def on_panel(done: int, total: int) -> None:
            finished_here = base_done + done - self._start_done
            avg = (time.monotonic() - self._t0) / finished_here if finished_here > 0 else None
            self._state["progress"] = {
                "page_done": done,
                "page_total": total,
                "page_eta": round(avg * (total - done)) if avg is not None else None,
                "job_eta": round(avg * (self._total - base_done - done))
                if avg is not None
                else None,
            }
            self._ctx.checkpoint(
                (base_done + done) / self._total,
                f"Compondo página {page.index} de {pages} · "
                f"quadro {min(done + 1, total)} de {total}…",
                self._state,
                focus=f"page:{page.id}",
            )

        return on_panel


class PageHandler(_Handler):
    payload_schema = PagePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        on_panel = _PanelProgress(ctx, {}, len(page.panels)).for_page(page, 0, len(book.pages))
        pipeline.render_comic_page(store, book, page, use_ai=payload.use_ai, on_panel=on_panel)
        return {"page_id": page.id}


class PagesHandler(_Handler):
    payload_schema = PagesPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagesPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if not book.pages:
            ctx.checkpoint(0.05, "Criando roteiro inicial…", focus="outline")
            pipeline.build_script(store, book, use_llm=False)
        state = dict(ctx.state)
        finished: list[str] = list(state.get("finished", []))
        wanted = payload.page_ids
        targets = [
            p
            for p in book.pages
            if (
                p.id in wanted
                if wanted is not None
                else (not payload.only_pending or p.status in {"pending", "error"})
            )
            and p.id not in finished
        ]
        done_panels = int(state.get("done_panels", 0))
        total_panels = done_panels + sum(len(p.panels) for p in targets)
        progress = _PanelProgress(ctx, state, total_panels, done_panels)
        for page in targets:
            on_panel = progress.for_page(page, done_panels, len(book.pages))
            on_panel(0, len(page.panels))
            pipeline.render_comic_page(store, book, page, use_ai=payload.use_ai, on_panel=on_panel)
            finished.append(page.id)
            done_panels += len(page.panels)
            state["finished"] = finished
            state["done_panels"] = done_panels
        return {"pages": len(finished)}


class CoverHandler(_Handler):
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
        ctx.checkpoint(0.2, f"Exportando ({payload.what or payload.channel})…")
        if payload.what == "cover":
            rev_id = pipeline.export_cover(store, book, pdfx=pdfx)
            return {"revision_id": rev_id, "what": "cover"}
        rev_id = pipeline.export_comic(
            store,
            book,
            channel=payload.channel,
            what=payload.what,
            pdfx=pdfx,
        )
        return {"revision_id": rev_id, "channel": payload.channel, "what": payload.what or "book"}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("comics.script", ScriptHandler(runtime), "Roteiro e decupagem"),
        ("comics.bible", BibleHandler(runtime), "Conceito e regras do guia"),
        ("comics.concept", ConceptHandler(runtime), "Guia da história (âncora, conceito, elenco)"),
        ("comics.anchor", AnchorHandler(runtime), "Âncora visual"),
        ("comics.sheet", SheetHandler(runtime), "Character sheet do elenco"),
        ("comics.page", PageHandler(runtime), "Composição de uma página"),
        ("comics.pages", PagesHandler(runtime), "Composição das páginas"),
        ("comics.page_edit", PageEditHandler(runtime), "Ajuste de página"),
        ("comics.review", ReviewHandler(runtime), "Revisão das páginas"),
        ("comics.cover", CoverHandler(runtime), "Capa"),
        ("comics.export", ExportHandler(runtime), "Exportação"),
    ):
        registry.register(job_type, handler, description)
