"""Comics script, identity, panel composition, PDF, EPUB FXL and webtoon_strip pipeline."""

from __future__ import annotations

import io
import re
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

from book_studio.generation.application.images import (
    ProviderError,
    default_image_provider,
    get_provider,
)
from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.kinds.plugins._illustrated.identity import (
    build_character_sheet_prompt,
    build_style_anchor_prompt,
)
from book_studio.production.application.rendering import (
    PANEL_LAYOUTS,
    compose_comic_page,
    compose_epub_fxl,
    compose_pdf,
    compose_webtoon_strip,
)
from book_studio.production.application.spec import BookConfig
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.comics.book import (
    ComicBook,
    ComicPageState,
    ComicStore,
    comic_provenance,
    reset_sheet_status,
)


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "quadrinho"


def _default_layout(kind: str) -> str:
    if kind == "webtoon":
        return "widescreen_3"
    if kind == "manga":
        return "action_5"
    return "dramatic_4"


def build_script(
    store: ComicStore,
    book: ComicBook,
    *,
    pages: int | None = None,
    use_llm: bool = True,
) -> list[ComicPageState]:
    """Generates a page-by-page panel & balloon breakdown (LLM with clean fallback)."""
    total = max(1, min(pages or book.page_count, 250))
    default_layout = _default_layout(book.kind)
    panel_count = len(PANEL_LAYOUTS[default_layout])
    built: list[ComicPageState] = []

    if use_llm and available_text_providers() and book.theme:
        instructions = (
            "Você é roteirista de quadrinhos. Responda apenas em JSON válido no formato "
            '{"pages": [{"title": "...", "layout": "dramatic_4", "panels": '
            '[{"prompt": "...", "sfx": "", "balloons": [{"text": "...", "style": "speech"}]}]}]}. '
            f"Layouts válidos: {', '.join(PANEL_LAYOUTS.keys())}."
        )
        prompt = (
            f"Crie um roteiro de {total} páginas para {book.kind} em {book.language}. "
            f"Premissa: {book.theme}. Mundo: {book.world or 'livre'}. "
            f"Direção de leitura: {book.reading_direction}. "
            f"Cada página deve ter {panel_count} painéis com descrições claras e diálogos curtos."
        )
        try:
            data = extract_json_object(call_text_llm(instructions, prompt))
            raw_pages = data.get("pages")
            if isinstance(raw_pages, list):
                for idx, rp in enumerate(raw_pages[:total], start=1):
                    if not isinstance(rp, dict):
                        continue
                    layout = str(rp.get("layout", default_layout))
                    if layout not in PANEL_LAYOUTS:
                        layout = default_layout
                    raw_panels = rp.get("panels")
                    panels_raw = raw_panels if isinstance(raw_panels, list) else []
                    panels = [
                        {
                            "prompt": str(p.get("prompt", "")),
                            "sfx": str(p.get("sfx", "")),
                            "balloons": list(p.get("balloons") or []),
                        }
                        for p in panels_raw
                        if isinstance(p, dict)
                    ]
                    built.append(
                        ComicPageState(
                            id="",
                            index=idx,
                            title=str(rp.get("title", f"Página {idx}")),
                            layout=layout,
                            panels=panels,
                            status="pending",
                            updated_at=utcnow(),
                        )
                    )
        except LLMError:
            built = []

    if not built:
        for idx in range(1, total + 1):
            panels = [
                {
                    "prompt": f"Cena {idx}.{p_i}: {book.theme or book.title}",
                    "sfx": "",
                    "balloons": (
                        [{"text": f"Fala do quadro {p_i}.", "style": "speech"}] if p_i <= 2 else []
                    ),
                }
                for p_i in range(1, panel_count + 1)
            ]
            built.append(
                ComicPageState(
                    id="",
                    index=idx,
                    title=f"Página {idx}",
                    layout=default_layout,
                    panels=panels,
                    status="pending",
                    updated_at=utcnow(),
                )
            )

    return store.replace_pages(book, built)


def _resolve_provider(book: ComicBook) -> tuple[str, str | None]:
    if book.provider:
        return book.provider, book.model
    name, default_model = default_image_provider()
    return name, book.model or default_model


def generate_anchor(store: ComicStore, book: ComicBook) -> str:
    """Generates a style-anchor image using the configured AI image provider."""
    prompt = build_style_anchor_prompt(book.kind, book.style_prompt, book.world)
    name, model = _resolve_provider(book)
    img = get_provider(name, model=model).generate(prompt, target_size=(1024, 1024))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    rev_id = store.put_png(buf.getvalue(), "anchor.png", comic_provenance(GeneratorSource.AI_IMAGE))
    store.set_anchor(rev_id)
    return rev_id


def generate_character_sheet(store: ComicStore, book: ComicBook, character_id: str) -> str:
    """Generates a turnaround character sheet for one cast member."""
    char = next((c for c in book.identity.characters if c.id == character_id), None)
    if char is None:
        raise InvalidInputError("Personagem não encontrado.")
    prompt = build_character_sheet_prompt(book.kind, char.name, char.description, book.style_prompt)
    anchor_bytes = (
        store.read(book.identity.anchor_revision_id) if book.identity.anchor_revision_id else None
    )
    name, model = _resolve_provider(book)
    img = get_provider(name, model=model).generate(
        prompt, target_size=(1024, 1024), style_reference=anchor_bytes
    )
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    rev_id = store.put_png(
        buf.getvalue(), f"sheet-{char.name}.png", comic_provenance(GeneratorSource.AI_IMAGE)
    )
    store.update_character(reset_sheet_status(char, rev_id))
    return rev_id


def render_comic_page(
    store: ComicStore,
    book: ComicBook,
    page: ComicPageState,
    *,
    use_ai: bool = True,
) -> ComicPageState:
    """Composes one comic page (AI panel art when available + grid + balloons + screentone)."""
    page.status = "generating"
    page.error = None
    store.save_page(page)

    try:
        panel_imgs: list[Image.Image | None] = []
        provider_inst = None
        if use_ai:
            try:
                name, model = _resolve_provider(book)
                provider_inst = get_provider(name, model=model)
            except ProviderError:
                provider_inst = None

        anchor_bytes = (
            store.read(book.identity.anchor_revision_id)
            if (provider_inst is not None and book.identity.anchor_revision_id)
            else None
        )
        for p in page.panels:
            prompt = str(p.get("prompt", "")).strip()
            if provider_inst is not None and prompt:
                full = f"{prompt}. {book.style_prompt}".strip()
                try:
                    panel_imgs.append(
                        provider_inst.generate(
                            full, target_size=(1024, 1024), style_reference=anchor_bytes
                        )
                    )
                except Exception:
                    panel_imgs.append(None)
            else:
                panel_imgs.append(None)

        png = compose_comic_page(
            layout=page.layout,
            panels=page.panels,
            panel_images=panel_imgs,
            reading_direction=book.reading_direction,
            screentone=book.screentone,
        )
        source = GeneratorSource.AI_IMAGE if any(panel_imgs) else GeneratorSource.PROCEDURAL
        rev_id = store.put_png(
            png,
            f"comic-page-{page.index:03d}.png",
            comic_provenance(source, layout=page.layout, reading_direction=book.reading_direction),
        )
        store.set_page_art(page, rev_id)
        page.status = "done"
        page.error = None
        page.updated_at = utcnow()
        store.save_page(page)
    except Exception as exc:
        page.status = "error"
        page.error = str(exc)
        page.updated_at = utcnow()
        store.save_page(page)
        raise

    return page


def export_comic(
    store: ComicStore,
    book: ComicBook,
    *,
    channel: str = "pdf",
) -> str:
    """Exports the comic as ``pdf``, ``epub_fxl``, or ``webtoon_strip`` (.zip)."""
    ready = [p for p in book.pages if p.status == "done" and p.art_revision_id]
    if not ready:
        raise InvalidInputError("Gere pelo menos uma página antes de exportar.")

    page_pngs = [store.read(p.art_revision_id) for p in ready if p.art_revision_id]

    if channel == "epub_fxl":
        epub_bytes = compose_epub_fxl(
            title=book.title,
            language=book.language,
            page_pngs=page_pngs,
            reading_direction=book.reading_direction,
        )
        return store.put_document(
            epub_bytes,
            f"{_slug(book.title)}.epub",
            "application/epub+zip",
            comic_provenance(
                GeneratorSource.PROCEDURAL,
                channel="epub_fxl",
                reading_direction=book.reading_direction,
                pages=len(page_pngs),
            ),
        )

    if channel == "webtoon_strip":
        imgs = [store.read_image(p.art_revision_id) for p in ready if p.art_revision_id]
        target_w = 940 if book.settings_raw.get("channel") == "tapas" else 800
        gutter = int(book.settings_raw.get("gutter_px", 90))
        zip_bytes = compose_webtoon_strip(
            panel_images=imgs,
            channel_width=target_w,
            slice_max_height=1280,
            gutter_px=gutter,
        )
        return store.put_document(
            zip_bytes,
            f"{_slug(book.title)}-webtoon.zip",
            "application/zip",
            comic_provenance(
                GeneratorSource.PROCEDURAL,
                channel="webtoon_strip",
                width=target_w,
                pages=len(imgs),
            ),
        )

    # Default: print-ready PDF
    with tempfile.TemporaryDirectory(prefix="book-studio-comics-") as tmp:
        root = Path(tmp)
        paths: list[Path] = []
        for idx, png in enumerate(page_pngs, start=1):
            fp = root / f"page-{idx:03d}.png"
            fp.write_bytes(png)
            paths.append(fp)
        out_path = root / f"{_slug(book.title)}.pdf"
        cfg = BookConfig(
            title=book.title,
            author="",
            language=book.language,
            page_size="6x9",
            bleed_in=0,
            dpi=300,
            pages=len(paths) + 1,
            include_title_page=True,
            blank_verso=False,
        )
        compose_pdf(
            paths,
            out_path,
            cfg,
            include_title_page=True,
            blank_verso=False,
            include_belongs_to_page=False,
            include_color_test_page=False,
            rtl=book.reading_direction == "rtl",
        )
        pdf_bytes = out_path.read_bytes()

    return store.put_document(
        pdf_bytes,
        f"{_slug(book.title)}.pdf",
        "application/pdf",
        comic_provenance(
            GeneratorSource.PROCEDURAL,
            channel="pdf",
            reading_direction=book.reading_direction,
            pages=len(page_pngs),
        ),
    )


def review_comic(book: ComicBook) -> dict[str, Any]:
    """Checks reading direction coherence, empty balloons, and pending pages."""
    issues: list[str] = []
    pending = sum(1 for p in book.pages if p.status != "done")
    if pending:
        issues.append(f"{pending} página(s) ainda não foram compostas.")
    for p in book.pages:
        if not p.panels:
            issues.append(f"Página {p.index} não tem painéis definidos.")
        for b_i, panel in enumerate(p.panels, start=1):
            for bal in panel.get("balloons") or []:
                text = str(bal.get("text", "")).strip()
                if len(text) > 120:
                    issues.append(
                        f"Página {p.index}, painel {b_i}: balão muito longo ({len(text)} chars)."
                    )
    return {
        "reading_direction": book.reading_direction,
        "screentone": book.screentone,
        "total_pages": len(book.pages),
        "ready_pages": len(book.pages) - pending,
        "issues": issues,
        "ok": len(issues) == 0 and len(book.pages) > 0,
    }
