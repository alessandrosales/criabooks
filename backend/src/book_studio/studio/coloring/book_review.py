"""AI review of the parts around the pages: front cover, wrap (back cover + spine), cover
size and the opening/closing pages.

The wrap cover and the text pages are drawn straight into PDF, so they are composed in a
temporary folder and rasterized for the vision model, exactly as they will be exported.
Cover size is checked by arithmetic, not by the model.
"""

from __future__ import annotations

import hashlib
import io
import json
from typing import Any

from PIL import Image

from book_studio.generation.application.llm import call_text_llm, extract_json_object
from book_studio.production.application.ports import PdfRasterizer
from book_studio.production.application.rendering import compose_cover_pdf, compose_pdf
from book_studio.shared.clock import utcnow
from book_studio.studio.coloring import export
from book_studio.studio.coloring.book import Book, BookStore
from book_studio.studio.coloring.pipeline import is_rtl, text_provider_for

_INSTRUCTIONS = (
    "You are the art editor of a book publisher reviewing a print file. You answer ONLY "
    "with a JSON object. Write every note in Brazilian Portuguese, short and concrete "
    "(what is wrong and where). Do not comment on line thickness in millimetres or on "
    "resolution."
)
_JSON_SHAPE = (
    '{"text": {"ok": true, "found": "<text you can read>", "notes": ""}, '
    '"layout": {"ok": true, "notes": ""}, "art": {"ok": true, "notes": ""}}'
)
_CHECK_LABELS = {"text": "Texto", "layout": "Diagramação", "art": "Arte", "size": "Tamanho"}
_PAGE_LABELS = {
    "title": "Folha de rosto",
    "belongs_to": "Página “Este livro pertence a”",
    "color_test": "Página de teste de cores",
    "copyright": "Página de copyright",
    "welcome": "Página de boas-vindas",
    "front": "Página inicial",
    "back": "Página final",
    "thanks": "Página de agradecimento",
    "more_books": "Página “mais livros”",
    "about": "Página sobre o autor e a editora",
}
_PREVIEW_DPI = 60
_MAX_SIDE = 1600


def fingerprint(book: Book) -> str:
    """Changes whenever anything these reviews look at changes."""
    s = book.settings
    payload = {
        "cover": book.cover.revision_id,
        "title": book.cover.title.strip() or book.title,
        "author": book.author,
        "synopsis": book.story_synopsis,
        "pages": len(book.pages),
        "settings": s.model_dump(mode="json"),
        "language": book.language,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _png(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((_MAX_SIDE, _MAX_SIDE))
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def _check(raw: object, name: str) -> dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {
        "name": name,
        "label": _CHECK_LABELS[name],
        "ok": bool(data.get("ok", False)),
        "notes": str(data.get("notes") or "").strip(),
    }
    if data.get("found"):
        out["found"] = str(data["found"]).strip()
    return out


def _ask(book: Book, prompt: str, image: bytes) -> list[dict[str, Any]]:
    provider, model = text_provider_for(book)
    answer = call_text_llm(_INSTRUCTIONS, prompt, provider=provider, model=model, image=_png(image))
    parsed = extract_json_object(answer)
    return [_check(parsed.get(k), k) for k in ("text", "layout", "art")]


def _item(key: str, label: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
    return {"key": key, "label": label, "ok": all(c["ok"] for c in checks), "checks": checks}


def _failed(key: str, label: str, exc: Exception) -> dict[str, Any]:
    return {"key": key, "label": label, "ok": False, "checks": [], "error": str(exc)}


# -- prompts -------------------------------------------------------------------------
def _front_prompt(book: Book) -> str:
    title = book.cover.title.strip() or book.title
    author = book.author.strip()
    color = "full color" if book.settings.cover_color else "black-and-white line art"
    return "\n\n".join(
        p
        for p in (
            "This image is the FRONT COVER artwork of a coloring book.",
            f'1. TEXT. The title must read exactly "{title}", spelled correctly, with no extra '
            "words. "
            + (f'The author line "{author}" may appear in small letters. ' if author else "")
            + "No other text (no slogans, page numbers or garbled letters).",
            "2. LAYOUT. The title is large and readable, not cut by the edges, and does not "
            "cover a character's face or the key action. Important elements keep a safe "
            "distance from the edges.",
            f"3. ART. Look for deformations (extra or missing fingers, limbs or eyes, melted "
            f"faces, broken objects) and check it is {color}, in the book's drawing style.",
            f"Answer with this JSON shape:\n{_JSON_SHAPE}",
        )
        if p
    )


def _wrap_prompt(book: Book, spine_text: bool) -> str:
    title = book.cover.title.strip() or book.title
    author = book.author.strip()
    synopsis = book.story_synopsis.strip()
    order = (
        "front cover on the LEFT, spine in the middle, back cover on the RIGHT (right-to-left book)"
        if is_rtl(book)
        else "back cover on the LEFT, spine in the middle, front cover on the RIGHT"
    )
    spine = (
        f'The spine shows the title "{title}"'
        + (f' and the author "{author}"' if author else "")
        + ", rotated, fitting inside the spine."
        if spine_text
        else "The spine has NO text (the book is too thin for spine text)."
    )
    back = (
        f'The back cover shows the title and this synopsis (it must match): "{synopsis[:700]}".'
        if synopsis
        else "The back cover shows the title (no synopsis was written)."
    )
    return "\n\n".join(
        [
            f"This image is the full WRAP COVER of a printed book, laid out flat: {order}. "
            "It includes the bleed around the edges.",
            f"1. TEXT. {back} {spine} Check spelling, that no text is garbled, and report "
            "the text you can read.",
            "2. LAYOUT. No text or important element crosses the spine folds or sits too "
            "close to the outer edges; the barcode area at the bottom of the back cover is "
            "empty; back cover text is readable against its background.",
            "3. ART. The front artwork is not stretched or cropped badly and its colours "
            "blend with the back cover and spine; no visible seams or deformations.",
            f"Answer with this JSON shape:\n{_JSON_SHAPE}",
        ]
    )


def _page_prompt(book: Book, kind: str) -> str:
    title = book.title
    author = book.author.strip()
    expected = {
        "title": f'the book title "{title}"' + (f' and the author "{author}"' if author else ""),
        "belongs_to": 'the heading "Este livro pertence a" (or its translation for the book '
        "language) with a line or space to write a name",
        "color_test": 'the heading "Página de Teste de Cores" (or its translation) and empty '
        "swatches to test colours",
        "copyright": "the copyright notice of the book (title, © year and holder, rights "
        "reserved), set in small type",
        "welcome": "a short welcome letter to the reader under a heading",
        "front": "an opening page of the book",
        "back": "a closing page of the book",
        "thanks": "a thank-you message and a polite request for an honest review, possibly "
        "with a QR code",
        "more_books": "an invitation to discover more books, with a QR code and its link",
        "about": "an about-the-publisher section with its logo, possibly after an "
        "about-the-author text",
    }[kind]
    return "\n\n".join(
        [
            f"This image is an interior page of a coloring book: {_PAGE_LABELS[kind]}. "
            f"It should show {expected}. Book language: {book.language}.",
            "1. TEXT. Every word is spelled correctly in the book language and matches what "
            "is expected; report the text you can read.",
            "2. LAYOUT. Nothing is cut off, overlapping or too close to the page edges; the "
            "page looks balanced and intentional.",
            "3. ART. Any illustration or ornament has no deformation. If the page has no "
            "art, answer ok.",
            f"Answer with this JSON shape:\n{_JSON_SHAPE}",
        ]
    )


# -- checks --------------------------------------------------------------------------
def _size_item(book: Book, art: Image.Image | None, pages: int) -> dict[str, Any]:
    profile = export._profile(book)
    geo = export._cover_geometry(book, pages)
    w_mm, h_mm = geo.total_w * 25.4, geo.total_h * 25.4
    notes = [
        f"Capa completa: {w_mm:.1f} x {h_mm:.1f} mm "
        f"(lombada {geo.spine_w * 25.4:.1f} mm, sangria {geo.bleed * 25.4:.1f} mm, "
        f"{pages} páginas, {profile.name})."
    ]
    ok = True
    if art is not None:
        panel_w, panel_h = geo.trim_w + geo.bleed, geo.trim_h + 2 * geo.bleed
        dpi = min(art.width / panel_w, art.height / panel_h)
        crop = abs((art.width / art.height) / (panel_w / panel_h) - 1)
        if dpi < 300:
            ok = False
            notes.append(
                f"A arte da capa tem {dpi:.0f} pixels por polegada no tamanho impresso; "
                "o mínimo para gráfica é 300."
            )
        if crop > 0.08:
            ok = False
            notes.append(
                f"A proporção da arte difere {crop * 100:.0f}% da capa: as bordas serão cortadas."
            )
    check = {"name": "size", "label": _CHECK_LABELS["size"], "ok": ok, "notes": " ".join(notes)}
    return _item("cover_size", "Tamanho da capa", [check])


def review_book_parts(
    store: BookStore, book: Book, rasterizer: PdfRasterizer | None
) -> dict[str, Any]:
    """Reviews cover, wrap, cover size and opening/closing pages; saves and returns it."""
    items: list[dict[str, Any]] = []
    profile = export._profile(book)
    s = book.settings
    can_raster = rasterizer is not None and rasterizer.available()

    with export.materialize(store, book) as files:
        ops = export._interior_ops(book, files, profile)
        pages = len(ops)
        art = Image.open(files.cover).convert("RGB") if files.cover else None

        # Front cover artwork.
        if files.cover is not None:
            try:
                items.append(
                    _item(
                        "cover_front",
                        "Capa",
                        _ask(book, _front_prompt(book), files.cover.read_bytes()),
                    )
                )
            except Exception as exc:
                items.append(_failed("cover_front", "Capa", exc))

        items.append(_size_item(book, art, pages))

        # Wrap: back cover + spine + front, rasterized from the real cover PDF.
        if files.cover is not None and can_raster:
            assert rasterizer is not None
            label = "Contracapa e lombada"
            try:
                geo = export._cover_geometry(book, pages)
                spine_text = export._spine_text_allowed(profile, pages, geo)
                pdf = files.cover.parent / "wrap.pdf"
                compose_cover_pdf(
                    pdf,
                    files.cover,
                    geo,
                    title=book.cover.title.strip() or book.title,
                    author=book.author,
                    author_bio=book.settings.author_bio,
                    synopsis=book.story_synopsis,
                    language=book.language,
                    spine_text=spine_text,
                    barcode_area=profile.id == "kdp_paperback",
                )
                image = rasterizer.rasterize(pdf, dpi=_PREVIEW_DPI)[0]
                items.append(
                    _item("cover_wrap", label, _ask(book, _wrap_prompt(book, spine_text), image))
                )
            except Exception as exc:
                items.append(_failed("cover_wrap", label, exc))

        # Opening and closing pages, rasterized from the real interior PDF.
        targets = [
            (number, op.kind) for number, op in enumerate(ops, start=1) if op.kind in _PAGE_LABELS
        ]
        if targets and files.pages and can_raster:
            assert rasterizer is not None
            pdf = files.pages[0].parent / "interior-review.pdf"
            try:
                compose_pdf(
                    files.pages,
                    pdf,
                    book.config(),
                    include_title_page=s.include_title_page,
                    blank_verso=s.blank_verso,
                    include_belongs_to_page=s.include_belongs_to_page,
                    include_color_test_page=s.include_color_test_page,
                    synopsis=book.story_synopsis,
                    publisher_logo=export._publisher_logo("vertical"),
                    profile=profile,
                    rtl=is_rtl(book),
                    matter=export.book_matter(book),
                )
                images = rasterizer.rasterize(
                    pdf, dpi=_PREVIEW_DPI * 2, pages=[n for n, _ in targets]
                )
            except Exception as exc:
                items.append(_failed("interior", "Páginas iniciais e finais", exc))
                images = []
            for (number, kind), image in zip(targets, images, strict=False):
                label = f"{_PAGE_LABELS[kind]} (p. {number})"
                try:
                    items.append(
                        _item(f"page_{number}", label, _ask(book, _page_prompt(book, kind), image))
                    )
                except Exception as exc:
                    items.append(_failed(f"page_{number}", label, exc))

    review: dict[str, Any] = {
        "fingerprint": fingerprint(book),
        "checked_at": utcnow().isoformat(),
        "items": items,
        "missing": [
            *(
                []
                if files.cover is not None
                else ["Capa ainda não gerada: capa e contracapa não foram revisadas."]
            ),
            *(
                []
                if can_raster
                else [
                    "Ghostscript indisponível: contracapa e páginas iniciais não foram revisadas."
                ]
            ),
        ],
    }
    store.save_story(book, book_review=review)
    return review
