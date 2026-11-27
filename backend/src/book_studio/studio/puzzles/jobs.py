"""Worker job handlers for procedural puzzles (``word_search`` and ``crossword``)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from book_studio.bootstrap import Runtime
from book_studio.generation.application.handlers import HandlerRegistry, JobContext
from book_studio.shared.errors import InvalidInputError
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


class PagePayload(BaseModel):
    page_id: str
    seed: int | None = None
    use_llm_clues: bool = True


class ExportPayload(BaseModel):
    include_answer_key: bool | None = None


class _Handler:
    def __init__(self, runtime: Runtime) -> None:
        self.runtime = runtime


class OutlineHandler(_Handler):
    payload_schema = OutlinePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, OutlinePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.1, "Montando roteiro e listas temáticas…")
        pages = pipeline.build_outline(store, book, count=payload.count, use_llm=payload.use_llm)
        return {"pages": len(pages)}


class GenerateHandler(_Handler):
    payload_schema = GeneratePayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, GeneratePayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        if not book.pages:
            ctx.checkpoint(0.05, "Montando roteiro inicial…")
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
                f"Gerando puzzle {page.index} de {len(book.pages)}…",
                state,
            )
            pipeline.generate_puzzle_page(store, book, page, use_llm_clues=payload.use_llm_clues)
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
        ctx.checkpoint(0.15, f"Gerando puzzle {page.index}…")
        pipeline.generate_puzzle_page(
            store, book, page, new_seed=payload.seed, use_llm_clues=payload.use_llm_clues
        )
        return {"page_id": page.id}


class ExportHandler(_Handler):
    payload_schema = ExportPayload

    def __call__(self, ctx: JobContext, payload: BaseModel) -> dict[str, Any] | None:
        assert isinstance(payload, ExportPayload)
        store = _store(self.runtime, ctx)
        book = store.load()
        ctx.checkpoint(0.2, "Montando PDF dos puzzles…")
        rev_id = pipeline.export_pdf(store, book, include_answer_key=payload.include_answer_key)
        return {"revision_id": rev_id}


def register(registry: HandlerRegistry, runtime: Runtime) -> None:
    for job_type, handler, description in (
        ("puzzles.outline", OutlineHandler(runtime), "Roteiro e listas de puzzles"),
        ("puzzles.generate", GenerateHandler(runtime), "Geração das grades de puzzles"),
        ("puzzles.page", PageHandler(runtime), "Geração de um puzzle"),
        ("puzzles.export", ExportHandler(runtime), "Exportação de PDF de puzzles"),
    ):
        registry.register(job_type, handler, description)
