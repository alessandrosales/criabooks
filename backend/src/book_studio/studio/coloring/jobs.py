"""Worker job handlers of the coloring book (v1 autopilot + per-item generation).

Every long step ends at a ``checkpoint``: pause and cancel take effect between provider
calls, and a resumed job continues from its saved ``state`` (v1 "continue de onde parou").
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.kinds.plugins._illustrated.identity import DetailLevel
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.coloring import book_review, export, pipeline
from book_studio.studio.coloring.book import Book, BookStore


def _store(runtime: Runtime, ctx: JobContext) -> BookStore:
    if ctx.publication_id is None:
        raise InvalidInputError("job sem publicação")
    return BookStore(runtime, ctx.workspace_id, ctx.publication_id)


def _reset_stuck(store: BookStore, book: Book) -> None:
    """A worker that died mid-generation leaves items 'generating': make them resumable."""
    for page in book.pages:
        if page.status == "generating":
            page.status = "done" if page.art_revision_id else "pending"
            store.save_page(page)
    for char in book.characters:
        if char.sheet_status == "generating":
            char.sheet_status = "ready" if char.sheet_revision_id else "empty"
            store.save_character(char)
    if book.cover.status == "generating":
        book.cover.status = "done" if book.cover.revision_id else "pending"
        store.save_cover(book.cover)


# -- payloads ----------------------------------------------------------------------
class AutopilotPayload(BaseModel):
    stop_after: Literal["blueprint", "sheets", "pdf"] = "pdf"
    resume: bool = False
    pages: int | None = Field(default=None, ge=1, le=200)
    redo_finishing: bool = False


class NoPayload(BaseModel):
    pass


class BlueprintPayload(BaseModel):
    pages: int | None = Field(default=None, ge=1, le=200)


class AnchorPayload(BaseModel):
    world: str = Field(default="", max_length=600)
    detail_level: DetailLevel | None = None


class SheetPayload(BaseModel):
    character_id: str


class PagePayload(BaseModel):
    page_id: str
    candidates: int = Field(default=1, ge=1, le=4)
    seed: int | None = None


class ConceptPayload(BaseModel):
    redo: bool = False  # False = only what is missing; True = every step again
    outline: bool = True  # also write the outline (never replaces pages that have art)


class PageEditPayload(BaseModel):
    page_id: str
    instruction: str = Field(min_length=2, max_length=1200)


class ReviewPayload(BaseModel):
    page_ids: list[str] | None = None  # None = every illustrated page
    parts: bool = True  # also cover, back cover, spine, cover size, opening/closing pages


class PagesPayload(BaseModel):
    page_ids: list[str] | None = None  # None = every pending/error page


class ExportPayload(BaseModel):
    what: Literal["interior", "interior_preview", "book", "cover"] = "book"
    pdfx: bool = False
    channel: Literal["pdf", "epub_fxl"] = "pdf"


# -- handlers ----------------------------------------------------------------------
class _Handler:
    payload_schema: type[BaseModel] = NoPayload

    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class AutopilotHandler(_Handler):
    """The whole book: blueprint → anchor → sheets → pages → finishing → cover → PDF."""

    payload_schema = AutopilotPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, AutopilotPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        state = dict(ctx.state)
        _reset_stuck(store, book)

        has_plan = bool(book.pages) and any(p.prompt.strip() for p in book.pages)
        if not state.get("blueprint") and not (payload.resume and has_plan):
            state["phase"] = "blueprint"
            ctx.checkpoint(
                0.03, "Criando conceito, elenco e roteiro completo…", state, focus="outline"
            )
            target = payload.pages or (book.briefing.page_count if book.briefing else 12)
            pipeline.apply_blueprint(store, book, target)
        state["blueprint"] = True
        if payload.stop_after == "blueprint":
            return {"stopped_after": "blueprint"}

        needs_anchor = book.identity.anchor_revision_id is None
        sheets = [c for c in book.characters if not pipeline.sheet_is_fresh(c)]
        pages = [p for p in book.pages if not (p.status == "done" and p.art_revision_id)]
        total = (
            (1 if needs_anchor else 0)
            + len(sheets)
            + (0 if payload.stop_after == "sheets" else len(pages) + 3)
        )
        done = 0

        def step(phase: str, message: str, focus: str | None = None) -> None:
            state["phase"] = phase
            ctx.checkpoint(0.08 + 0.9 * done / max(1, total), message, state, focus=focus)

        if needs_anchor:
            step("anchor", "Gerando âncora visual de estilo do livro…", "anchor")
            pipeline.ensure_anchor(store, book)
            done += 1

        for i, char in enumerate(sheets, start=1):
            step(
                "sheets",
                f"Gerando character sheet ({i}/{len(sheets)}): {char.name}…",
                f"character:{char.id}",
            )
            pipeline.render_sheet(store, book, char)
            done += 1
        if payload.stop_after == "sheets":
            return {"stopped_after": "sheets"}

        for page in pages:
            step(
                "pages", f"Ilustrando página {page.index} de {len(book.pages)}…", f"page:{page.id}"
            )
            pipeline.generate_page(store, book, page)
            done += 1

        errors: list[str] = []
        if not state.get("finishing") or payload.redo_finishing:
            step("finishing", "Lendo o livro pronto para criar título, sinopse e direção de capa…")
            try:
                pipeline.apply_finishing(store, book)
                state["finishing"] = True
            except Exception as exc:
                errors.append(f"textos finais: {exc}")
        done += 1

        if book.settings.cover_include and (
            book.cover.revision_id is None or payload.redo_finishing
        ):
            step("cover", "Criando a capa…", "cover")
            try:
                pipeline.render_cover(store, book)
            except Exception as exc:
                errors.append(f"capa: {exc}")
        done += 1

        step("export", "Montando prévia em PDF…")
        export.export_interior(store, book, preview=True, with_cover=True)
        done += 1
        if errors:
            raise RuntimeError(
                "Livro montado, mas parte da finalização falhou: " + "; ".join(errors)
            )
        return {"pages": len(book.pages)}


class BibleHandler(_Handler):
    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.1, "Escrevendo o guia da história…", focus="bible")
        bible = pipeline.generate_bible(store, store.load())
        return {"characters": len(bible.characters)}


class ConceptHandler(_Handler):
    """ "Conceito e regras" in one go: style anchor → concept (bible) → cast and sheets."""

    payload_schema = ConceptPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ConceptPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        state = dict(ctx.state)
        _reset_stuck(store, book)

        if not state.get("anchor") and (payload.redo or book.identity.anchor_revision_id is None):
            ctx.checkpoint(0.05, "Gerando a âncora visual…", state, focus="anchor")
            pipeline.generate_anchor(store, book)
        state["anchor"] = True

        if not state.get("bible") and (payload.redo or book.story_bible is None):
            ctx.checkpoint(0.25, "Escrevendo o conceito e as regras…", state, focus="bible")
            bible = pipeline.generate_bible(store, book)
            store.save_bible(book, bible.model_copy(update={"locked": True}))
        state["bible"] = True

        if not state.get("cast"):
            ctx.checkpoint(0.45, "Montando o elenco…", state, focus="cast")
            pipeline.sync_bible_cast(store, book)
        state["cast"] = True

        finished: list[str] = list(state.get("sheets", []))
        targets = [
            c
            for c in book.characters
            if c.id not in finished
            and (payload.redo or not c.sheet_revision_id or not pipeline.sheet_is_fresh(c))
        ]
        total = len(targets) + len(finished)
        for char in targets:
            ctx.checkpoint(
                0.5 + 0.45 * len(finished) / max(1, total),
                f"Gerando character sheet ({len(finished) + 1}/{total}): {char.name}…",
                state,
                focus=f"character:{char.id}",
            )
            pipeline.render_sheet(store, book, char)
            finished.append(char.id)
            state["sheets"] = finished
        outline = "kept"
        has_outline = any(p.prompt.strip() for p in book.pages)
        has_art = any(p.art_revision_id for p in book.pages)
        if (
            payload.outline
            and not state.get("outline")
            and (not has_outline or (payload.redo and not has_art))
        ):
            ctx.checkpoint(0.97, "Escrevendo o roteiro…", state, focus="outline")
            target = book.briefing.page_count if book.briefing else 12
            pipeline.apply_blueprint(store, book, target)
            outline = "written"
        state["outline"] = True
        return {
            "characters": len(book.characters),
            "sheets": len(finished),
            "outline": outline,
            "pages": len(book.pages),
        }


class BlueprintHandler(_Handler):
    payload_schema = BlueprintPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, BlueprintPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.1, "Criando conceito, elenco e roteiro completo…", focus="outline")
        target = payload.pages or (book.briefing.page_count if book.briefing else 12)
        pipeline.apply_blueprint(store, book, target)
        return {"pages": len(book.pages)}


class AnchorHandler(_Handler):
    payload_schema = AnchorPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, AnchorPayload)
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.1, "Gerando âncora visual de estilo…", focus="anchor")
        pipeline.generate_anchor(
            store, store.load(), payload.world, detail_level=payload.detail_level
        )
        return None


class SheetHandler(_Handler):
    payload_schema = SheetPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, SheetPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        char = book.character(payload.character_id)
        ctx.checkpoint(0.1, f"Gerando character sheet: {char.name}…", focus=f"character:{char.id}")
        char.sheet_status = "generating"
        char.error = None
        store.save_character(char)
        try:
            pipeline.render_sheet(store, book, char)
        except Exception as exc:
            char.sheet_status = "error"
            char.error = str(exc)
            store.save_character(char)
            raise
        return None


class PageHandler(_Handler):
    payload_schema = PagePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.1, f"Ilustrando página {page.index}…", focus=f"page:{page.id}")
        pipeline.generate_page(store, book, page, candidates=payload.candidates, seed=payload.seed)
        return None


class PageEditHandler(_Handler):
    """Edits one page keeping its current image as the anchor."""

    payload_schema = PageEditPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PageEditPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.1, f"Ajustando a página {page.index}…", focus=f"page:{page.id}")
        pipeline.edit_page(store, book, page, payload.instruction)
        return None


class ReviewHandler(_Handler):
    """AI review of the illustrated pages: text, deformations and strokes vs. category."""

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
                review = pipeline.review_page(store, book, page)
                issues += 0 if review["ok"] else 1
            except Exception as exc:
                failures += 1
                page.review = {"revision_id": page.art_revision_id, "error": str(exc)}
                store.save_page(page)
            finished.append(page.id)
            state["finished"] = finished
        parts_issues = 0
        if payload.parts and payload.page_ids is None and not state.get("parts"):
            ctx.checkpoint(0.92, "Revisando capa, contracapa, lombada e páginas iniciais…", state)
            parts_review = book_review.review_book_parts(
                store, store.load(), self.runtime.rasterizer
            )
            items: list[dict[str, Any]] = parts_review["items"]
            parts_issues = sum(1 for item in items if not item["ok"])
            state["parts"] = True
        if targets and failures == len(targets):
            raise RuntimeError("A revisão falhou em todas as páginas; veja o erro em cada página")
        return {
            "pages": len(finished),
            "issues": issues,
            "failures": failures,
            "parts_issues": parts_issues,
        }


class PagesHandler(_Handler):
    """Batch: pending pages ('Gerar pendentes') or a chosen list (e.g. off-standard ones)."""

    payload_schema = PagesPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagesPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        _reset_stuck(store, book)
        state = dict(ctx.state)
        finished: list[str] = list(state.get("finished", []))
        wanted = payload.page_ids
        targets = [
            p
            for p in book.pages
            if (p.id in wanted if wanted is not None else p.status in {"pending", "error"})
            and p.id not in finished
        ]
        total = len(targets) + len(finished)
        failures = 0
        for page in targets:
            ctx.checkpoint(
                len(finished) / max(1, total),
                f"Ilustrando página {page.index}…",
                state,
                focus=f"page:{page.id}",
            )
            ensure_anchor_first = book.identity.anchor_revision_id is None
            if ensure_anchor_first:
                pipeline.ensure_anchor(store, book)
            try:
                pipeline.generate_page(store, book, page)
            except Exception:
                failures += 1
            finished.append(page.id)
            state["finished"] = finished
        if failures:
            raise RuntimeError(f"{failures} página(s) falharam; veja o erro em cada página")
        return {"pages": len(finished)}


class CoverHandler(_Handler):
    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.1, "Criando a capa…", focus="cover")
        pipeline.render_cover(store, store.load())
        return None


class FinishingHandler(_Handler):
    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(
            0.1, "Lendo o livro para criar título, sinopse e direção de capa…", focus="finishing"
        )
        pipeline.apply_finishing(store, store.load())
        return None


class ExportHandler(_Handler):
    payload_schema = ExportPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ExportPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if payload.channel == "epub_fxl":
            ctx.checkpoint(0.2, "Montando o EPUB…")
            return {"revision_id": export.export_epub_fxl(store, book), "what": "epub"}
        pdfx = self.runtime.pdfx if payload.pdfx else None
        ctx.checkpoint(0.2, "Montando o PDF…")
        if payload.what == "cover":
            revision = export.export_cover(store, book, pdfx=pdfx)
        else:
            revision = export.export_interior(
                store,
                book,
                preview=payload.what != "interior",
                pdfx=pdfx,
                with_cover=payload.what == "book",
            )
        return {"revision_id": revision, "what": payload.what}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("coloring.autopilot", AutopilotHandler(runtime), "Livro inteiro (piloto automático)"),
        ("coloring.bible", BibleHandler(runtime), "Guia da história"),
        (
            "coloring.concept",
            ConceptHandler(runtime),
            "Conceito e regras (âncora, conceito e elenco)",
        ),
        ("coloring.blueprint", BlueprintHandler(runtime), "Conceito, elenco e roteiro"),
        ("coloring.anchor", AnchorHandler(runtime), "Âncora de estilo"),
        ("coloring.sheet", SheetHandler(runtime), "Character sheet"),
        ("coloring.page", PageHandler(runtime), "Uma página"),
        ("coloring.pages", PagesHandler(runtime), "Várias páginas"),
        ("coloring.page_edit", PageEditHandler(runtime), "Ajuste de página"),
        ("coloring.review", ReviewHandler(runtime), "Revisão das páginas"),
        ("coloring.cover", CoverHandler(runtime), "Capa"),
        ("coloring.finishing", FinishingHandler(runtime), "Título, sinopse e direção de capa"),
        ("coloring.export", ExportHandler(runtime), "Exportação (PDF ou EPUB)"),
    ):
        registry.register(job_type, handler, description)
