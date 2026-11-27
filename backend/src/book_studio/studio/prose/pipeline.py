"""Prose book outline, drafting, review and PDF / epub_reflow export pipeline."""

from __future__ import annotations

import re
from typing import Any

from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.production.application.rendering import compose_epub_reflow, compose_prose_pdf
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.prose.book import ChapterState, ProseBook, ProseStore, prose_provenance


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "livro"


def build_outline(
    store: ProseStore,
    book: ProseBook,
    *,
    count: int | None = None,
    use_llm: bool = True,
) -> list[ChapterState]:
    """Builds a chapter-by-chapter outline via LLM with a clean structured fallback."""
    total = max(1, min(count or (book.briefing.chapter_count if book.briefing else 8), 120))
    premise = book.briefing.premise if book.briefing else book.title
    chapters: list[ChapterState] = []

    if use_llm and available_text_providers() and premise:
        instructions = (
            "Você é editor de livros. Responda apenas em JSON válido no formato "
            '{"chapters": [{"title": "Capítulo 1: ...", "summary": "..."}]}.'
        )
        prompt = (
            f"Crie o sumário de {total} capítulos em {book.language} para o livro '{book.title}'. "
            f"Premissa: {premise}."
        )
        try:
            data = extract_json_object(call_text_llm(instructions, prompt))
            raw_ch = data.get("chapters")
            if isinstance(raw_ch, list):
                for idx, item in enumerate(raw_ch[:total], start=1):
                    if not isinstance(item, dict):
                        continue
                    chapters.append(
                        ChapterState(
                            id="",
                            index=idx,
                            title=str(item.get("title") or f"Capítulo {idx}"),
                            summary=str(item.get("summary") or ""),
                            status="pending",
                            updated_at=utcnow(),
                        )
                    )
        except LLMError:
            chapters = []

    if not chapters:
        for idx in range(1, total + 1):
            chapters.append(
                ChapterState(
                    id="",
                    index=idx,
                    title=f"Capítulo {idx}",
                    summary=f"Desenvolvimento da parte {idx} de {book.title}.",
                    status="pending",
                    updated_at=utcnow(),
                )
            )

    return store.replace_chapters(book, chapters)


def draft_chapter(store: ProseStore, book: ProseBook, ch: ChapterState) -> ChapterState:
    """Drafts chapter prose via LLM (or populates a clean starter draft if offline)."""
    premise = book.briefing.premise if book.briefing else book.title
    if available_text_providers():
        instructions = (
            f"Escreva em {book.language} com prosa clara, natural e envolvente. "
            "Separe parágrafos com uma linha em branco. Não inclua o título do capítulo no início."
        )
        prompt = (
            f"Livro: {book.title}. Premissa: {premise}. "
            f"Escreva o {ch.title}. Resumo do capítulo: {ch.summary or 'Livre'}."
        )
        text = call_text_llm(instructions, prompt).strip()
    else:
        text = f"{ch.summary or premise}\n\nEscreva ou cole aqui o texto completo deste capítulo."
    ch.body = text
    ch.status = "done" if ch.word_count > 0 else "pending"
    ch.updated_at = utcnow()
    store.save_chapter(ch)
    return ch


def review_prose(book: ProseBook) -> dict[str, Any]:
    """Checks chapter completeness, word count, and front-matter metadata."""
    issues: list[str] = []
    empty_chapters = [c.index for c in book.chapters if not c.body.strip()]
    if not book.chapters:
        issues.append("Nenhum capítulo cadastrado ainda.")
    elif empty_chapters:
        issues.append(f"{len(empty_chapters)} capítulo(s) ainda estão vazios.")
    if not book.settings.author.strip():
        issues.append("Nome do(a) autor(a) não preenchido nas configurações.")
    total_words = sum(c.word_count for c in book.chapters)
    return {
        "chapters": len(book.chapters),
        "completed_chapters": len(book.chapters) - len(empty_chapters),
        "total_words": total_words,
        "issues": issues,
        "ok": len(book.chapters) > 0 and not empty_chapters,
    }


def export_prose(store: ProseStore, book: ProseBook, *, channel: str = "pdf") -> str:
    """Exports the prose book as print-ready ``pdf`` or ``epub_reflow``."""
    if not book.chapters:
        raise InvalidInputError("Adicione pelo menos um capítulo antes de exportar.")

    chapter_dicts: list[dict[str, Any]] = []
    for ch in book.chapters:
        fig_bytes = store.read(ch.figure_revision_id) if ch.figure_revision_id else None
        chapter_dicts.append(
            {
                "title": ch.title or f"Capítulo {ch.index}",
                "body": ch.body,
                "figure_bytes": fig_bytes,
                "figure_caption": ch.figure_caption,
                "figure_alt": ch.figure_alt,
            }
        )

    if channel == "epub_reflow":
        epub_bytes = compose_epub_reflow(
            title=book.title,
            author=book.settings.author,
            language=book.language,
            chapters=chapter_dicts,
            isbn=book.settings.isbn,
            dedication=book.settings.dedication,
        )
        return store.put_document(
            epub_bytes,
            f"{_slug(book.title)}.epub",
            "application/epub+zip",
            prose_provenance(GeneratorSource.PROCEDURAL, channel="epub_reflow"),
        )

    pdf_bytes = compose_prose_pdf(
        title=book.title,
        author=book.settings.author,
        chapters=chapter_dicts,
        trim=book.settings.trim.value,
        font_size_pt=book.settings.font_size_pt,
        isbn=book.settings.isbn,
        dedication=book.settings.dedication,
        open_on_recto=book.settings.open_on_recto,
    )
    return store.put_document(
        pdf_bytes,
        f"{_slug(book.title)}.pdf",
        "application/pdf",
        prose_provenance(GeneratorSource.PROCEDURAL, channel="pdf"),
    )
