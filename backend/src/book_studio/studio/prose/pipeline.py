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
from book_studio.production.application.ports import PdfxConverter
from book_studio.production.application.rendering import compose_epub_reflow, compose_prose_pdf
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio import guide, print_export
from book_studio.studio.prose.book import (
    KIND_LABEL,
    ChapterState,
    ProseBook,
    ProseStore,
    prose_provenance,
)

_MAX_REVIEW_CHARS = 14000


# -- story guide ---------------------------------------------------------------------
def generate_bible(store: ProseStore, book: ProseBook) -> guide.GuideBible:
    """Writes "Conceito e regras" from the briefing with the prose guidelines."""
    bible = guide.generate_bible(
        kind=book.kind,
        kind_label=f"{KIND_LABEL.get(book.kind, book.kind)} "
        f"({book.briefing.genre.value if book.briefing else 'ficção'})",
        title=book.title,
        language=book.language,
        briefing=book.briefing.model_dump(mode="json") if book.briefing else None,
        units=book.briefing.chapter_count if book.briefing else 8,
        unit_label=book.unit_label,
        with_cast=book.with_cast,
    )
    store.save_bible(bible)
    return bible


def sync_cast(store: ProseStore, book: ProseBook) -> int:
    return guide.sync_cast(book.bible, book.identity.characters, store.add_character)


def _context(book: ProseBook) -> str:
    lines = [f"Diretrizes: {guide.guidelines_for(book.kind)}"]
    ctx = guide.bible_context(book.bible)
    if ctx:
        lines.append(f"Guia da história:\n{ctx}")
    cast = "; ".join(
        f"{c.name}: {c.description}" for c in book.identity.characters if c.description
    )
    if cast:
        lines.append(f"Elenco: {cast}")
    if book.avoid.strip():
        lines.append(f"Evitar: {book.avoid.strip()}")
    return "\n".join(lines)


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
            "Você é editor de livros. Siga o guia da história. Responda apenas em JSON "
            'válido no formato {"chapters": [{"title": "Capítulo 1: ...", "summary": "..."}]}.'
        )
        prompt = (
            f"Crie o sumário de {total} capítulos em {book.language} para o livro '{book.title}'. "
            f"Premissa: {premise}.\n{_context(book)}"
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
        before = "; ".join(
            f"{c.title}: {c.summary}" for c in book.chapters if c.index < ch.index and c.summary
        )
        prompt = (
            f"Livro: {book.title}. Premissa: {premise}.\n{_context(book)}\n"
            f"Capítulos anteriores: {before or 'nenhum'}.\n"
            f"Escreva o {ch.title}. Resumo do capítulo: {ch.summary or 'Livre'}."
        )
        text = call_text_llm(instructions, prompt).strip()
    else:
        text = f"{ch.summary or premise}\n\nEscreva ou cole aqui o texto completo deste capítulo."
    ch.body = text
    ch.status = "done" if ch.word_count > 0 else "pending"
    ch.review = None
    ch.updated_at = utcnow()
    store.save_chapter(ch)
    return ch


def edit_chapter(
    store: ProseStore, book: ProseBook, ch: ChapterState, instruction: str
) -> ChapterState:
    """Rewrites the chapter applying only the requested change."""
    text = instruction.strip()
    if not text:
        raise InvalidInputError("Descreva a alteração do capítulo.")
    if not ch.body.strip():
        raise InvalidInputError("Escreva o capítulo antes de ajustá-lo.")
    if not available_text_providers():
        raise InvalidInputError("Configure um provedor de texto para ajustar com IA.")
    instructions = (
        f"Você é editor de texto em {book.language}. Reescreva o capítulo aplicando apenas a "
        "alteração pedida; mantenha o restante, a voz e os fatos. Separe parágrafos com uma "
        "linha em branco. Responda só com o texto do capítulo, sem título."
    )
    prompt = (
        f"{_context(book)}\nCapítulo: {ch.title}.\nAlteração: {text}\n\nTexto atual:\n{ch.body}"
    )
    ch.body = call_text_llm(instructions, prompt).strip()
    ch.status = "done" if ch.word_count > 0 else "pending"
    ch.review = None
    ch.updated_at = utcnow()
    store.save_chapter(ch)
    return ch


_REVIEW_KEYS = {
    "consistency": "coerência com o guia da história: nomes, fatos, tom, regras e linha do tempo",
    "language": "ortografia, gramática, pontuação e repetições",
    "structure": "o capítulo cumpre o resumo, tem arco próprio e ritmo adequado ao público",
}


def review_chapter(store: ProseStore, book: ProseBook, ch: ChapterState) -> dict[str, Any]:
    """AI review of one chapter against the guide and the language standard."""
    if not ch.body.strip():
        raise InvalidInputError("Capítulo vazio.")
    body = ch.body[:_MAX_REVIEW_CHARS]
    prompt = (
        f"{_context(book)}\nPúblico: {book.briefing.audience if book.briefing else 'geral'}.\n"
        f"Capítulo {ch.index}: {ch.title}. Resumo previsto: {ch.summary or 'livre'}.\n\n{body}"
    )
    review = guide.ask_review(guide.review_instructions(_REVIEW_KEYS), prompt, tuple(_REVIEW_KEYS))
    ch.review = review
    store.save_chapter(ch)
    return review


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


def _chapter_dicts(store: ProseStore, book: ProseBook) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for ch in book.chapters:
        fig_bytes = store.read(ch.figure_revision_id) if ch.figure_revision_id else None
        out.append(
            {
                "title": ch.title or f"Capítulo {ch.index}",
                "body": ch.body,
                "figure_bytes": fig_bytes,
                "figure_caption": ch.figure_caption,
                "figure_alt": ch.figure_alt,
            }
        )
    return out


def _matter_kwargs(book: ProseBook) -> dict[str, Any]:
    """Copyright and closing pages of the typeset book (shared publishing settings)."""
    s = book.settings
    return {
        "language": book.language,
        "imprint": s.imprint,
        "copyright_year": s.copyright_year,
        "author_bio": s.author_bio,
        "include_copyright": s.include_copyright_page,
        "include_thanks": s.include_thanks_page,
        "review_url": s.review_url,
        "more_books_url": s.more_books_url,
        "welcome_title": s.welcome_title if s.include_welcome_page else "",
        "welcome_text": s.welcome_text if s.include_welcome_page else "",
        "thanks_title": s.thanks_title,
        "thanks_text": s.thanks_text,
        "include_about": s.include_about_page,
    }


def _prose_page_count(store: ProseStore, book: ProseBook) -> int:
    return print_export.count_prose_pages(
        title=book.title,
        author=book.settings.author,
        chapters=_chapter_dicts(store, book),
        trim=book.settings.trim.value,
        font_size_pt=book.settings.font_size_pt,
        isbn=book.settings.isbn,
        dedication=book.settings.dedication,
        open_on_recto=book.settings.open_on_recto,
        publisher_logo=print_export.publisher_logo("vertical"),  # same pages as the export
        **_matter_kwargs(book),
    )


def preflight(store: ProseStore, book: ProseBook, pdfx: PdfxConverter) -> print_export.Preflight:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    size_key, trim_in = print_export.resolve_page_size(
        {**book.settings_raw, "trim": book.settings.trim.value}, default="6x9"
    )
    physical_pages = _prose_page_count(store, book)
    completed = sum(1 for ch in book.chapters if ch.word_count > 0)
    return print_export.compute_prose_preflight(
        total_chapters=len(book.chapters),
        completed_chapters=completed,
        physical_pages=physical_pages,
        size_key=size_key,
        trim_in=trim_in,
        profile=profile,
        paper=paper,
        cover_ready=book.cover.revision_id is not None,
        pdfx=pdfx,
    )


def geometry(
    store: ProseStore, book: ProseBook, pdfx: PdfxConverter
) -> print_export.CoverGeometryOut:
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(
        {**book.settings_raw, "trim": book.settings.trim.value}, default="6x9"
    )
    physical_pages = _prose_page_count(store, book)
    interior_pages = profile.padded_pages(physical_pages) if physical_pages > 0 else 0
    return print_export.build_cover_geometry_out(
        profile=profile,
        paper=paper,
        trim_in=trim_in,
        interior_pages=interior_pages,
        cover_ready=book.cover.revision_id is not None,
        pdfx=pdfx,
        rtl=False,
    )


def render_cover(store: ProseStore, book: ProseBook) -> None:
    cover = book.cover
    title = cover.title.strip() or book.title
    _, trim_in = print_export.resolve_page_size(
        {**book.settings_raw, "trim": book.settings.trim.value}, default="6x9"
    )
    cover.status = "generating"
    cover.error = None
    store.save_cover(cover)
    try:
        png_bytes, provider_name, model = print_export.generate_cover_png(
            title=title,
            kind_label=KIND_LABEL.get(book.kind, book.kind),
            synopsis=book.synopsis,
            custom_prompt=cover.prompt,
            style_prompt=str(book.settings_raw.get("style_prompt", "")),
            language=book.language,
            provider_name=str(book.settings_raw.get("provider", "")),
            model=str(book.settings_raw.get("model", "")).strip() or None,
            trim_in=trim_in,
        )
        asset = store.asset_of(cover.revision_id) if cover.revision_id else None
        rev_id = store.put_png(
            png_bytes,
            "cover.png",
            prose_provenance(
                GeneratorSource.AI_IMAGE, provider=provider_name, model=model, role="cover"
            ),
            asset,
        )
        store.set_cover_art(cover, rev_id)
        cover.status = "done"
    except (print_export.CancelRequestedError, print_export.PauseRequestedError):
        cover.status = "done" if cover.revision_id else "pending"
        cover.error = None
        raise
    except Exception as exc:
        cover.status = "error"
        cover.error = str(exc)
        raise
    finally:
        cover.updated_at = utcnow()
        store.save_cover(cover)


def export_cover(
    store: ProseStore,
    book: ProseBook,
    *,
    pdfx: PdfxConverter | None = None,
) -> str:
    if book.cover.revision_id is None:
        raise InvalidInputError("Gere a capa antes de exportar a capa completa")
    profile, paper = print_export.resolve_profile(book.settings_raw)
    _, trim_in = print_export.resolve_page_size(
        {**book.settings_raw, "trim": book.settings.trim.value}, default="6x9"
    )
    physical_pages = _prose_page_count(store, book)
    interior_pages = profile.padded_pages(physical_pages) if physical_pages > 0 else 0
    pdf_bytes, name = print_export.build_wrap_cover_pdf(
        cover_bytes=store.read(book.cover.revision_id),
        trim_in=trim_in,
        interior_pages=interior_pages,
        profile=profile,
        paper=paper,
        title=book.cover.title.strip() or book.title,
        author=book.settings.author,
        synopsis=book.synopsis,
        rtl=False,
        pdfx=pdfx,
        language=book.language,
    )
    return store.put_document(
        pdf_bytes,
        name,
        "application/pdf",
        prose_provenance(GeneratorSource.PROCEDURAL, role="export", what="cover", file=name),
    )


def export_prose(
    store: ProseStore,
    book: ProseBook,
    *,
    channel: str = "pdf",
    what: print_export.ExportWhat | None = None,
    pdfx: PdfxConverter | None = None,
) -> str:
    """Exports the prose book as ``pdf`` (book/interior/pdfx) or ``epub_reflow``."""
    if channel == "pdf" and what == "interior":
        report_errors = preflight(store, book, pdfx or print_export.NoPdfx()).interior_errors
        if report_errors:
            raise InvalidInputError("O miolo ainda não está pronto: " + " ".join(report_errors))

    if not book.chapters:
        raise InvalidInputError("Adicione pelo menos um capítulo antes de exportar.")

    chapter_dicts = _chapter_dicts(store, book)

    if channel == "epub_reflow":
        epub_bytes = compose_epub_reflow(
            title=book.title,
            author=book.settings.author,
            language=book.language,
            chapters=chapter_dicts,
            isbn=book.settings.isbn,
            dedication=book.settings.dedication,
            **{k: v for k, v in _matter_kwargs(book).items() if k != "language"},
        )
        return store.put_document(
            epub_bytes,
            f"{_slug(book.title)}.epub",
            "application/epub+zip",
            prose_provenance(GeneratorSource.PROCEDURAL, channel="epub_reflow"),
        )

    cover_bytes = (
        store.read(book.cover.revision_id)
        if what == "book" and book.cover.revision_id is not None
        else None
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
        cover_image=cover_bytes,
        publisher_logo=print_export.publisher_logo("vertical"),
        **_matter_kwargs(book),
    )
    if what == "book":
        base_name = f"{_slug(book.title)}-livro.pdf"
    elif what in {"interior", "interior_preview"}:
        base_name = f"{_slug(book.title)}-miolo.pdf"
    else:
        base_name = f"{_slug(book.title)}.pdf"

    pdf_bytes, name = print_export.finish_pdf_bytes(
        pdf_bytes,
        base_name,
        pdfx=pdfx,
        mode="gray",
        title=book.title,
    )
    return store.put_document(
        pdf_bytes,
        name,
        "application/pdf",
        prose_provenance(GeneratorSource.PROCEDURAL, channel="pdf", what=what or "book"),
    )
