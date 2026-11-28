"""Worker job handlers for procedural puzzles (``word_search`` and ``crossword``)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.shared.errors import InvalidInputError
from book_studio.studio.print_export import ExportWhat
from book_studio.studio.puzzles import pipeline
from book_studio.studio.puzzles.book import PuzzleStore


def _store(runtime: Runtime, ctx: JobContext) -> PuzzleStore:
    if ctx.publication_id is None:
        raise InvalidInputError("job sem publicação")
    return PuzzleStore(runtime, ctx.workspace_id, ctx.publication_id)


class OutlinePayload(BaseModel):
    count: int | None = Field(default=None, ge=1, le=500)
    use_llm: bool = True


class GeneratePayload(BaseModel):
    only_pending: bool = True
    use_llm_clues: bool = True
    use_ai: bool = True


class PagePayload(BaseModel):
    page_id: str
    seed: int | None = None
    use_llm_clues: bool = True
    use_ai: bool = True


class ExportPayload(BaseModel):
    what: ExportWhat | None = None
    pdfx: bool = False
    include_answer_key: bool | None = None


class NoPayload(BaseModel):
    pass


class ConceptPayload(BaseModel):
    redo: bool = False
    outline: bool = True


class PageEditPayload(BaseModel):
    page_id: str
    instruction: str = Field(min_length=2, max_length=1200)


class ReviewPayload(BaseModel):
    page_ids: list[str] | None = None


class _Handler:
    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class OutlineHandler(_Handler):
    payload_schema = OutlinePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, OutlinePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.1, "Montando roteiro e listas temáticas…", focus="outline")
        pages = pipeline.build_outline(store, book, count=payload.count, use_llm=payload.use_llm)
        return {"pages": len(pages)}


class GenerateHandler(_Handler):
    payload_schema = GeneratePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, GeneratePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if not book.pages:
            ctx.checkpoint(0.05, "Montando roteiro inicial…", focus="outline")
            pipeline.build_outline(store, book, use_llm=payload.use_llm_clues)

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
                f"Gerando a página {page.index} de {len(book.pages)}…",
                state,
                focus=f"page:{page.id}",
            )
            pipeline.generate_puzzle_page(
                store,
                book,
                page,
                use_llm_clues=payload.use_llm_clues,
                use_ai=payload.use_ai,
            )
            finished.append(page.id)
            state["finished"] = finished
        return {"pages": len(finished)}


class PageHandler(_Handler):
    payload_schema = PagePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PagePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.15, f"Gerando a página {page.index}…", focus=f"page:{page.id}")
        pipeline.generate_puzzle_page(
            store,
            book,
            page,
            new_seed=payload.seed,
            use_llm_clues=payload.use_llm_clues,
            use_ai=payload.use_ai,
        )
        return {"page_id": page.id}


class BibleHandler(_Handler):
    payload_schema = NoPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        store = _store(self.runtime, ctx)
        ctx.checkpoint(0.15, "Escrevendo o conceito e as regras…", focus="bible")
        bible = pipeline.generate_bible(store, store.load())
        return {"blocks": len(bible.beats)}


class ConceptHandler(_Handler):
    """The whole guide: concept and rules → page plan."""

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
        outline = "kept"
        generated = any(p.puzzle_revision_id for p in book.pages)
        if payload.outline and (not book.pages or (payload.redo and not generated)):
            ctx.checkpoint(
                0.5, "Montando o plano de páginas e as listas temáticas…", focus="outline"
            )
            pipeline.build_outline(store, book)
            outline = "written"
        return {"outline": outline}


class PageEditHandler(_Handler):
    payload_schema = PageEditPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, PageEditPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        page = book.page(payload.page_id)
        ctx.checkpoint(0.15, f"Ajustando a página {page.index}…", focus=f"page:{page.id}")
        pipeline.edit_puzzle_page(store, book, page, payload.instruction)
        return {"page_id": page.id}


class ReviewHandler(_Handler):
    """AI review of the generated pages (content and legibility)."""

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
            if p.puzzle_revision_id and (wanted is None or p.id in wanted) and p.id not in finished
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
                review = pipeline.review_puzzle_page(store, book, page)
                issues += 0 if review["ok"] else 1
            except Exception as exc:
                failures += 1
                page.review = {"revision_id": page.puzzle_revision_id, "error": str(exc)}
                store.save_page(page)
            finished.append(page.id)
            state["finished"] = finished
        if targets and failures == len(targets):
            raise RuntimeError("A revisão falhou em todas as páginas; veja o erro em cada página")
        return {"pages": len(finished), "issues": issues, "failures": failures}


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
        ctx.checkpoint(0.2, "Montando o PDF…")
        if payload.what == "cover":
            rev_id = pipeline.export_cover(store, book, pdfx=pdfx)
        else:
            rev_id = pipeline.export_pdf(
                store,
                book,
                include_answer_key=payload.include_answer_key,
                what=payload.what,
                pdfx=pdfx,
            )
        return {"revision_id": rev_id, "what": payload.what or "book"}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("puzzles.outline", OutlineHandler(runtime), "Plano de páginas"),
        ("puzzles.generate", GenerateHandler(runtime), "Geração das páginas"),
        ("puzzles.page", PageHandler(runtime), "Geração de uma página"),
        ("puzzles.bible", BibleHandler(runtime), "Conceito e regras do livro"),
        ("puzzles.concept", ConceptHandler(runtime), "Guia (conceito e plano de páginas)"),
        ("puzzles.page_edit", PageEditHandler(runtime), "Ajuste de página"),
        ("puzzles.review", ReviewHandler(runtime), "Revisão das páginas"),
        ("puzzles.cover", CoverHandler(runtime), "Capa"),
        ("puzzles.export", ExportHandler(runtime), "Exportação do PDF"),
    ):
        registry.register(job_type, handler, description)
