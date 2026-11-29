"""Interior PDF, wrap cover, KDP/print preflight and PDF/X (ported from v1 ``web/app.py``).

Page images live in the blob store; they are materialized into a temporary directory
for the PDF writers, and every exported file is stored back as a publication asset.
"""

from __future__ import annotations

import io
import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from pydantic import BaseModel

from book_studio.production.application.ports import PdfxConverter
from book_studio.production.application.rendering import (
    BookMatter,
    CoverGeometry,
    PageOp,
    compose_cover_pdf,
    compose_epub_fxl,
    compose_pdf,
    cover_geometry,
    describe_adjustment,
    epub_back_matter,
    epub_front_matter,
    interior_adjustments,
    plan_interior,
)
from book_studio.production.application.spec import PAGE_SIZES_IN, PrintProfile, get_profile
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.provenance import GeneratorSource
from book_studio.studio.coloring.book import Book, BookStore, provenance
from book_studio.studio.coloring.pipeline import is_rtl
from book_studio.studio.coloring.reports import line_report, reading_report
from book_studio.studio.matter import build_matter, matter_issues

_PRODUCTION_ASSETS = Path(__file__).resolve().parents[2] / "production" / "assets"


def _publisher_logo(variant: str = "vertical") -> Path | None:
    path = _PRODUCTION_ASSETS / f"criabooks-logo-{variant}.png"
    return path if path.exists() else None


@dataclass
class Materialized:
    pages: list[Path]  # generated pages only, in order
    planned: list[Path]  # every scripted page (missing ones point at a non-existent path)
    cover: Path | None


@contextmanager
def materialize(store: BookStore, book: Book) -> Iterator[Materialized]:
    with tempfile.TemporaryDirectory(prefix="book-studio-") as tmp:
        root = Path(tmp)
        pages: list[Path] = []
        planned: list[Path] = []
        for page in book.pages:
            path = root / f"page-{page.index:03d}.png"
            planned.append(path)
            if page.status == "done" and page.art_revision_id:
                path.write_bytes(store.read(page.art_revision_id))
                pages.append(path)
        cover: Path | None = None
        if book.cover.revision_id:
            cover = root / "cover.png"
            cover.write_bytes(store.read(book.cover.revision_id))
        yield Materialized(pages, planned, cover)


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "livro"


def _profile(book: Book) -> PrintProfile:
    return get_profile(book.settings.print_profile.value)


def book_matter(book: Book) -> BookMatter:
    """Copyright, welcome, thank-you, more-books and about pages of the coloring book."""
    return build_matter(book.settings, title=book.title, language=book.language, personal_use=True)


def _interior_ops(book: Book, files: Materialized, profile: PrintProfile | None) -> list[PageOp]:
    s = book.settings
    return plan_interior(
        files.planned,
        include_title_page=s.include_title_page,
        blank_verso=s.blank_verso,
        include_belongs_to_page=s.include_belongs_to_page,
        include_color_test_page=s.include_color_test_page,
        profile=profile,
        rtl=is_rtl(book),
        matter=book_matter(book),
        publisher_logo=_publisher_logo("vertical"),
    )


def _publishable_pages(profile: PrintProfile, interior_pages: int) -> int:
    pages = max(interior_pages, profile.min_pages)
    return pages + (pages % 2)


def _cover_geometry(book: Book, interior_pages: int) -> CoverGeometry:
    profile = _profile(book)
    pages = _publishable_pages(profile, interior_pages)
    return cover_geometry(
        book.config().trim_size_in,
        profile.spine_in(pages, book.settings.paper.value),
        profile.bleed_in,
        rtl=is_rtl(book),
    )


def _spine_text_allowed(profile: PrintProfile, pages: int, geo: CoverGeometry) -> bool:
    return (
        profile.has_spine and pages >= profile.spine_text_min_pages and geo.spine_text_room() > 0.12
    )


class Preflight(BaseModel):
    physical_pages: int
    print_pages: int
    profile: str
    profile_name: str
    gutter_mm: float
    adjusted_pages: list[int]
    off_standard_pages: list[int]
    interior_errors: list[str]
    errors: list[str]
    warnings: list[str]


class PublishGeometryOut(BaseModel):
    profile: str
    profile_name: str
    pages: int
    paper: str
    has_spine: bool
    spine_mm: float
    spine_text: bool
    bleed_mm: float
    total_w_mm: float
    total_h_mm: float
    cover_ready: bool
    pdfx_available: bool
    # Data to type into the KDP title setup.
    trim_w_in: float
    trim_h_in: float
    trim_w_mm: float
    trim_h_mm: float
    interior_bleed: bool
    spine_in: float
    total_w_in: float
    total_h_in: float
    dpi: int
    large_trim: bool
    illustrated_pages: int
    print_cost_usd: float | None
    min_list_price_usd: float | None


def preflight(store: BookStore, book: Book, pdfx: PdfxConverter) -> Preflight:
    cfg = book.config()
    errors: list[str] = []
    warnings: list[str] = []
    with materialize(store, book) as files:
        if len(files.pages) != len(book.pages):
            errors.append("Há ilustrações pendentes.")
        profile = _profile(book)
        base_ops = _interior_ops(book, files, None)
        physical_pages = len(base_ops)
        matter_errors, matter_warnings = matter_issues(base_ops, book.language)
        errors.extend(matter_errors)
        warnings.extend(matter_warnings)
        ops = _interior_ops(book, files, profile)
        rounded = len(ops)
        if rounded < profile.min_pages:
            errors.append(
                f"{profile.name} exige pelo menos {profile.min_pages} páginas. Contagem prevista: {rounded}."
            )
        if rounded > profile.max_pages:
            errors.append(
                f"{profile.name} aceita no máximo {profile.max_pages} páginas. Contagem prevista: {rounded}."
            )
        if rounded > physical_pages:
            warnings.append(
                f"{rounded - physical_pages} página(s) em branco serão adicionadas para fechar "
                f"múltiplo de {profile.page_multiple}."
            )
        if profile.supported_sizes and cfg.page_size not in profile.supported_sizes:
            errors.append(f"O formato escolhido não é um tamanho padrão de {profile.name}.")
        gutter = profile.gutter_in(rounded)
        warnings.append(
            f"Margem interna (lombada) de {gutter * 25.4:.1f} mm para {rounded} páginas; "
            f"externa de {profile.outside(cfg.bleed_in > 0) * 25.4:.1f} mm."
        )
        if profile.spine_per_page_in:
            warnings.append(f"Lombada estimada: {profile.spine_in(rounded) * 25.4:.1f} mm.")
        try:
            adjustments = interior_adjustments(ops, cfg, profile, rtl=is_rtl(book))
        except (OSError, ValueError):
            adjustments = []
        warnings.extend(describe_adjustment(adj) for adj in adjustments)
        warnings.extend(profile.notes)
        trim_w, trim_h = cfg.trim_size_in
        for path in files.pages:
            with Image.open(path) as image:
                width, height = image.size
            if min(width / trim_w, height / trim_h) < 300:
                warnings.append(
                    f"{path.name} tem menos de 300 pixels por polegada no tamanho de impressão."
                )
    warnings.extend(reading_report(book).warnings)
    lines = line_report(book)
    warnings.extend(lines.warnings)
    interior_errors = errors.copy()
    geo = _cover_geometry(book, rounded)
    if book.cover.revision_id is None:
        errors.append("Gere a capa para montar a capa completa (contracapa e lombada).")
    if profile.has_spine:
        if _spine_text_allowed(profile, rounded, geo):
            warnings.append(f"Lombada de {geo.spine_w * 25.4:.1f} mm com título e autor.")
        else:
            warnings.append(
                f"Lombada de {geo.spine_w * 25.4:.1f} mm sem texto "
                f"(texto na lombada a partir de {profile.spine_text_min_pages} páginas)."
            )
    warnings.append(
        "Revise direitos, metadados e a declaração de conteúdo gerado por IA antes de publicar."
    )
    if not pdfx.available():
        warnings.append("Ghostscript não encontrado: a exportação PDF/X fica indisponível.")
    warnings.append("Confira os arquivos no KDP Print Previewer e revise uma prova física.")
    return Preflight(
        physical_pages=physical_pages,
        print_pages=rounded,
        profile=profile.id,
        profile_name=profile.name,
        gutter_mm=round(gutter * 25.4, 1),
        adjusted_pages=[a.page_number for a in adjustments],
        off_standard_pages=lines.off_standard,
        interior_errors=interior_errors,
        errors=errors,
        warnings=warnings,
    )


def _amazon_us_print_cost(pages: int, large: bool) -> float:
    """Amazon.com black-ink paperback on white/cream paper (KDP "Paperback Printing Cost")."""
    if pages <= 110:
        return 2.84 if large else 2.30
    return round(1.00 + pages * (0.017 if large else 0.012), 2)


def _min_list_price(cost: float) -> float:
    """Lowest list price KDP accepts: 60% royalty from US$ 9.99, 50% at or below US$ 9.98."""
    at_60 = cost / 0.6
    if at_60 >= 9.99:
        return round(at_60 + 0.004, 2)
    at_50 = cost / 0.5
    return round(min(at_50, 9.99) + 0.004, 2)


def geometry(store: BookStore, book: Book, pdfx: PdfxConverter) -> PublishGeometryOut:
    profile = _profile(book)
    with materialize(store, book) as files:
        pages = len(_interior_ops(book, files, profile))
    geo = _cover_geometry(book, pages)
    trim_w, trim_h = book.config().trim_size_in
    large = trim_w > 6.12 or trim_h > 9.0
    kdp_pages = _publishable_pages(profile, pages)
    cost = _amazon_us_print_cost(kdp_pages, large) if profile.id == "kdp_paperback" else None
    return PublishGeometryOut(
        profile=profile.id,
        profile_name=profile.name,
        pages=pages,
        paper=book.settings.paper.value,
        has_spine=profile.has_spine,
        spine_mm=round(geo.spine_w * 25.4, 1),
        spine_text=_spine_text_allowed(profile, pages, geo),
        bleed_mm=round(geo.bleed * 25.4, 1),
        total_w_mm=round(geo.total_w * 25.4, 1),
        total_h_mm=round(geo.total_h * 25.4, 1),
        cover_ready=book.cover.revision_id is not None,
        pdfx_available=pdfx.available(),
        trim_w_in=round(trim_w, 3),
        trim_h_in=round(trim_h, 3),
        trim_w_mm=round(trim_w * 25.4, 1),
        trim_h_mm=round(trim_h * 25.4, 1),
        interior_bleed=book.config().bleed_in > 0,
        spine_in=round(geo.spine_w, 3),
        total_w_in=round(geo.total_w, 3),
        total_h_in=round(geo.total_h, 3),
        dpi=book.config().dpi,
        large_trim=large,
        illustrated_pages=len(book.pages),
        print_cost_usd=cost,
        min_list_price_usd=_min_list_price(cost) if cost is not None else None,
    )


def _finish(
    store: BookStore, path: Path, name: str, pdfx: PdfxConverter | None, mode: str, title: str
) -> str:
    if pdfx is not None:
        out = path.with_name(path.stem + "-x.pdf")
        pdfx.convert(path, out, mode=mode, title=title)  # type: ignore[arg-type]
        path, name = out, name.replace(".pdf", "-pdfx.pdf")
    return store.put_file(
        path.read_bytes(),
        name,
        "application/pdf",
        provenance(GeneratorSource.PROCEDURAL, role="export", file=name),
    )


def export_interior(
    store: BookStore,
    book: Book,
    *,
    preview: bool = False,
    pdfx: PdfxConverter | None = None,
    with_cover: bool = False,
) -> str:
    """Interior PDF (no cover unless ``with_cover``: the preview the author reads). Returns revision id."""
    report_errors = preflight(store, book, pdfx or _NoPdfx()).interior_errors
    if report_errors and not preview:
        raise InvalidInputError("O miolo ainda não está pronto: " + " ".join(report_errors))
    s = book.settings
    with materialize(store, book) as files:
        if not files.pages:
            raise InvalidInputError("Gere ao menos uma página para montar o miolo")
        path = files.pages[0].parent / "interior.pdf"
        compose_pdf(
            files.pages,
            path,
            book.config(),
            include_title_page=s.include_title_page,
            blank_verso=s.blank_verso,
            include_belongs_to_page=s.include_belongs_to_page,
            include_color_test_page=s.include_color_test_page,
            cover_image=files.cover if with_cover and s.cover_include else None,
            synopsis=book.story_synopsis,
            publisher_logo=_publisher_logo("vertical"),
            profile=_profile(book),
            rtl=is_rtl(book),
            matter=book_matter(book),
        )
        name = f"{slug(book.title)}-{'livro' if with_cover else 'miolo'}.pdf"
        return _finish(store, path, name, pdfx, "gray", book.title)


def _fit_on_page(png: bytes, size: tuple[int, int]) -> bytes:
    """Centers an image on a white canvas the size of the interior pages (keeps the EPUB viewport uniform)."""
    with Image.open(io.BytesIO(png)) as source:
        img = source.convert("RGB")
    img.thumbnail(size)
    canvas = Image.new("RGB", size, "white")
    canvas.paste(img, ((size[0] - img.width) // 2, (size[1] - img.height) // 2))
    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()


_PREVIEW_DPI = 100


def matter_preview(book: Book) -> tuple[list[bytes], list[bytes]]:
    """Front and back pages (title, copyright, welcome, thanks, about...) as PNGs, in book order.

    Same layouts as the exported EPUB, drawn at the trim size, for the in-app reader.
    """
    s = book.settings
    width_in, height_in = PAGE_SIZES_IN[s.page_size.value]
    size = (round(width_in * _PREVIEW_DPI), round(height_in * _PREVIEW_DPI))
    matter = book_matter(book)
    logo = _publisher_logo("vertical")
    front = epub_front_matter(
        size,
        title=book.title,
        author=book.author,
        synopsis=book.story_synopsis,
        language=book.language,
        include_title=s.include_title_page,
        include_belongs_to=s.include_belongs_to_page,
        include_color_test=s.include_color_test_page,
        matter=matter,
        logo=logo,
    )
    return list(front), list(epub_back_matter(size, matter, logo))


def export_epub_fxl(store: BookStore, book: Book) -> str:
    """EPUB 3 fixed-layout: cover, front matter, every page and the closing pages.

    Print-only blanks and padding are left out; the cover is also declared as the cover image.
    """
    s = book.settings
    with materialize(store, book) as files:
        if not files.pages:
            raise InvalidInputError("Gere ao menos uma página para exportar o EPUB")
        illustrations = [path.read_bytes() for path in files.pages]
        with Image.open(io.BytesIO(illustrations[0])) as first:
            size = first.size
        cover = files.cover.read_bytes() if files.cover is not None and s.cover_include else None
        matter = book_matter(book)
        logo = _publisher_logo("vertical")
        front = epub_front_matter(
            size,
            title=book.title,
            author=book.author,
            synopsis=book.story_synopsis,
            language=book.language,
            include_title=s.include_title_page,
            include_belongs_to=s.include_belongs_to_page,
            include_color_test=s.include_color_test_page,
            matter=matter,
            logo=logo,
        )
        back = epub_back_matter(size, matter, logo)
        pngs = [*([_fit_on_page(cover, size)] if cover else []), *front, *illustrations, *back]
        data = compose_epub_fxl(
            title=book.title,
            language=book.language,
            page_pngs=pngs,
            reading_direction="rtl" if is_rtl(book) else "ltr",
            author=book.author or "Criabooks",
            cover_png=cover,
        )
    name = f"{slug(book.title)}.epub"
    return store.put_file(
        data,
        name,
        "application/epub+zip",
        provenance(GeneratorSource.PROCEDURAL, role="export", file=name, channel="epub_fxl"),
    )


def export_cover(store: BookStore, book: Book, *, pdfx: PdfxConverter | None = None) -> str:
    if book.cover.revision_id is None:
        raise InvalidInputError("Gere a capa antes de exportar a capa completa")
    profile = _profile(book)
    with materialize(store, book) as files:
        pages = len(_interior_ops(book, files, profile))
        geo = _cover_geometry(book, pages)
        assert files.cover is not None
        path = files.cover.parent / "cover.pdf"
        compose_cover_pdf(
            path,
            files.cover,
            geo,
            title=book.cover.title.strip() or book.title,
            author=book.author,
            author_bio=book.settings.author_bio,
            synopsis=book.story_synopsis,
            publisher_logo=_publisher_logo("horizontal"),
            spine_text=_spine_text_allowed(profile, pages, geo),
            barcode_area=profile.id == "kdp_paperback",
            language=book.language,
        )
        return _finish(store, path, f"{slug(book.title)}-capa.pdf", pdfx, "cmyk", book.title)


class _NoPdfx:
    def available(self) -> bool:
        return False

    def convert(self, src: Path, dst: Path, *, mode: str, title: str) -> Path:  # pragma: no cover
        raise InvalidInputError("PDF/X indisponível")
