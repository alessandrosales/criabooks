"""Shared print-ready export, preflight, cover geometry and cover state for all studios.

Follows the same contract as ``studio.coloring.export`` so every book kind
(puzzles, comics, prose and coloring) shares one export standard:
- ``Preflight`` (readiness checks, page counts, gutter, errors & warnings)
- ``CoverGeometryOut`` (trim, spine, bleed, wrap dimensions, PDF/X availability)
- ``CoverState`` / ``CoverOut`` / ``CoverIn`` (stored in ``SectionRole.COVER``)
- 5 print/reading deliverables: reading PDF (``book``), print interior (``interior``),
  full wrap cover (``cover``), and PDF/X-3 variants for interior and cover.
"""

from __future__ import annotations

import io
import re
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from PIL import Image
from pydantic import BaseModel, Field

from book_studio.generation.application.handlers import CancelRequestedError, PauseRequestedError
from book_studio.generation.application.images import (
    default_image_provider,
    generate_matching,
    get_provider,
)
from book_studio.production.application.ports import ColorMode, PdfxConverter
from book_studio.production.application.rendering import (
    BookMatter,
    CoverGeometry,
    compose_cover_pdf,
    compose_prose_pdf,
    cover_geometry,
    describe_adjustment,
    fit_color_to_page,
    interior_adjustments,
    plan_interior,
)
from book_studio.production.application.spec import (
    PAGE_SIZES_IN,
    BookConfig,
    PageSizeName,
    PrintProfile,
    get_profile,
)
from book_studio.publishing.application.service import (
    Block,
    Page,
    PublicationService,
    PublicationTree,
    SectionRole,
)
from book_studio.shared.errors import InvalidInputError
from book_studio.shared.ids import WorkspaceId
from book_studio.studio.matter import matter_issues

COVER_BLOCK = "cover_art"
_PRODUCTION_ASSETS = Path(__file__).resolve().parents[1] / "production" / "assets"

EXTRA_TRIM_IN: dict[str, tuple[float, float]] = {
    "5.5x8.5": (5.5, 8.5),
    "7x10": (7.0, 10.0),
    "6.69x9.61": (6.69, 9.61),  # US comic
    "b6": (round(128 / 25.4, 3), round(182 / 25.4, 3)),  # tankobon, same as b6_jp
}

ExportWhat = Literal["interior", "interior_preview", "book", "cover"]


def publisher_logo(variant: str = "vertical") -> Path | None:
    path = _PRODUCTION_ASSETS / f"criabooks-logo-{variant}.png"
    return path if path.exists() else None


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "livro"


# -- schemas (identical to studio.coloring.export / api) -----------------------------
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


class CoverGeometryOut(BaseModel):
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


class CoverOut(BaseModel):
    title: str
    prompt: str
    status: str
    error: str | None
    revision_id: str | None
    updated_at: datetime | None

    @classmethod
    def of(cls, cover: CoverState) -> CoverOut:
        return cls(
            title=cover.title,
            prompt=cover.prompt,
            status=cover.status,
            error=cover.error,
            revision_id=cover.revision_id,
            updated_at=cover.updated_at,
        )


class CoverIn(BaseModel):
    title: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=2000)


@dataclass
class CoverState:
    page_id: str
    title: str = ""
    prompt: str = ""
    status: str = "pending"
    error: str | None = None
    updated_at: datetime | None = None
    block_id: str | None = None
    revision_id: str | None = None

    def data(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "prompt": self.prompt,
            "status": self.status,
            "error": self.error,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# -- cover persistence via PublicationService ----------------------------------------
def _cover_from_page(page: Page, blocks: list[Block]) -> CoverState:
    d = page.data
    block = next((b for b in blocks if b.type == COVER_BLOCK), None)
    return CoverState(
        page_id=page.id,
        title=str(d.get("title", "")),
        prompt=str(d.get("prompt", "")),
        status=str(d.get("status", "pending")),
        error=d.get("error"),
        updated_at=datetime.fromisoformat(d["updated_at"]) if d.get("updated_at") else None,
        block_id=block.id if block else None,
        revision_id=block.revision_id if block else None,
    )


def ensure_cover_state(
    publications: PublicationService,
    ws: WorkspaceId,
    publication_id: str,
    tree: PublicationTree,
) -> CoverState:
    """Returns the publication's ``CoverState``, lazily creating ``SectionRole.COVER`` if needed."""
    cover_sec_id: str | None = None
    for st in tree.sections:
        if st.section.role is SectionRole.COVER:
            cover_sec_id = st.section.id
            if st.pages:
                return _cover_from_page(st.pages[0].page, st.pages[0].blocks)
            break
    if cover_sec_id is None:
        cover_sec_id = publications.ensure_section(ws, publication_id, SectionRole.COVER, "Capa").id
    page = publications.add_page(ws, cover_sec_id, "cover")
    return CoverState(page_id=page.id)


def save_cover_state(publications: PublicationService, ws: WorkspaceId, cover: CoverState) -> None:
    publications.update_page(ws, cover.page_id, data=cover.data())


def set_cover_art_block(
    publications: PublicationService, ws: WorkspaceId, cover: CoverState, revision_id: str
) -> None:
    if cover.block_id is None:
        block = publications.add_block(ws, cover.page_id, COVER_BLOCK, {}, revision_id)
        cover.block_id = block.id
    else:
        publications.update_block(ws, cover.block_id, revision_id=revision_id)
    cover.revision_id = revision_id


# -- profile & geometry helpers ------------------------------------------------------
def resolve_profile(settings_raw: dict[str, Any]) -> tuple[PrintProfile, str]:
    profile_id = str(settings_raw.get("print_profile") or "").strip() or None
    paper = str(settings_raw.get("paper") or "white").strip() or "white"
    return get_profile(profile_id), paper


def resolve_page_size(
    settings_raw: dict[str, Any], *, default: PageSizeName = "6x9"
) -> tuple[str, tuple[float, float]]:
    raw = str(settings_raw.get("page_size") or settings_raw.get("trim") or "").strip()
    if raw in PAGE_SIZES_IN:
        return raw, PAGE_SIZES_IN[raw]
    if raw in EXTRA_TRIM_IN:
        return raw, EXTRA_TRIM_IN[raw]
    return default, PAGE_SIZES_IN[default]


def book_config_for(
    *,
    title: str,
    author: str,
    language: str,
    settings_raw: dict[str, Any],
    pages: int,
    default_size: PageSizeName = "6x9",
    include_title_page: bool = True,
    blank_verso: bool = False,
) -> BookConfig:
    size_key, trim_in = resolve_page_size(settings_raw, default=default_size)
    tabulated = size_key in PAGE_SIZES_IN
    page_size: PageSizeName = size_key if tabulated else default_size  # type: ignore[assignment]
    bleed_raw = settings_raw.get("bleed_in")
    bleed_in = float(bleed_raw) if isinstance(bleed_raw, (int, float)) else 0.0
    return BookConfig(
        title=title,
        author=author,
        language=language,
        page_size=page_size,
        trim_override_in=None if tabulated else trim_in,
        trim_key="" if tabulated else size_key,
        bleed_in=max(0.0, min(0.5, bleed_in)),
        dpi=300,
        pages=max(1, pages),
        include_title_page=include_title_page,
        blank_verso=blank_verso,
    )


def publishable_pages(profile: PrintProfile, interior_pages: int) -> int:
    pages = max(interior_pages, profile.min_pages)
    return pages + (pages % 2)


def spine_text_allowed(profile: PrintProfile, pages: int, geo: CoverGeometry) -> bool:
    return (
        profile.has_spine and pages >= profile.spine_text_min_pages and geo.spine_text_room() > 0.12
    )


def build_cover_geometry_out(
    *,
    profile: PrintProfile,
    paper: str,
    trim_in: tuple[float, float],
    interior_pages: int,
    cover_ready: bool,
    pdfx: PdfxConverter,
    rtl: bool = False,
) -> CoverGeometryOut:
    pages = publishable_pages(profile, interior_pages)
    geo = cover_geometry(trim_in, profile.spine_in(pages, paper), profile.bleed_in, rtl=rtl)
    return CoverGeometryOut(
        profile=profile.id,
        profile_name=profile.name,
        pages=interior_pages,
        paper=paper,
        has_spine=profile.has_spine,
        spine_mm=round(geo.spine_w * 25.4, 1),
        spine_text=spine_text_allowed(profile, pages, geo),
        bleed_mm=round(geo.bleed * 25.4, 1),
        total_w_mm=round(geo.total_w * 25.4, 1),
        total_h_mm=round(geo.total_h * 25.4, 1),
        cover_ready=cover_ready,
        pdfx_available=pdfx.available(),
    )


# -- image-based preflight (puzzles & comics) ----------------------------------------
def compute_image_preflight(
    *,
    planned_count: int,
    ready_revisions: Sequence[str],
    read_bytes: Callable[[str], bytes],
    cfg: BookConfig,
    profile: PrintProfile,
    paper: str,
    cover_ready: bool,
    pdfx: PdfxConverter,
    include_title_page: bool = True,
    blank_verso: bool = False,
    extra_pages: int = 0,
    rtl: bool = False,
    missing_pages_error: str = "Há páginas pendentes.",
    extra_warnings: Sequence[str] = (),
    matter: BookMatter | None = None,
) -> Preflight:
    errors: list[str] = []
    warnings: list[str] = []

    if planned_count == 0:
        errors.append("Adicione e gere pelo menos uma página antes de exportar para gráfica.")
    elif len(ready_revisions) < planned_count:
        errors.append(missing_pages_error)

    with tempfile.TemporaryDirectory(prefix="book-studio-preflight-") as tmp:
        root = Path(tmp)
        planned_paths: list[Path] = []
        ready_paths: list[Path] = []
        for idx in range(1, max(planned_count, len(ready_revisions)) + 1):
            fp = root / f"page-{idx:03d}.png"
            planned_paths.append(fp)
            if idx <= len(ready_revisions):
                fp.write_bytes(read_bytes(ready_revisions[idx - 1]))
                ready_paths.append(fp)

        base_ops = plan_interior(
            planned_paths,
            include_title_page=include_title_page,
            blank_verso=blank_verso,
            include_belongs_to_page=False,
            include_color_test_page=False,
            profile=None,
            rtl=rtl,
            matter=matter,
        )
        matter_errors, matter_warnings = matter_issues(base_ops, cfg.language)
        errors.extend(matter_errors)
        warnings.extend(matter_warnings)
        physical_pages = len(base_ops) + extra_pages
        rounded = profile.padded_pages(physical_pages)

        if rounded < profile.min_pages:
            errors.append(
                f"{profile.name} exige pelo menos {profile.min_pages} páginas. "
                f"Contagem prevista: {rounded}."
            )
        if rounded > profile.max_pages:
            errors.append(
                f"{profile.name} aceita no máximo {profile.max_pages} páginas. "
                f"Contagem prevista: {rounded}."
            )
        if rounded > physical_pages:
            warnings.append(
                f"{rounded - physical_pages} página(s) em branco serão adicionadas para fechar "
                f"múltiplo de {profile.page_multiple}."
            )
        if profile.supported_sizes and cfg.size_key not in profile.supported_sizes:
            errors.append(f"O formato escolhido não é um tamanho padrão de {profile.name}.")

        gutter = profile.gutter_in(rounded)
        warnings.append(
            f"Margem interna (lombada) de {gutter * 25.4:.1f} mm para {rounded} páginas; "
            f"externa de {profile.outside(cfg.bleed_in > 0) * 25.4:.1f} mm."
        )
        if profile.spine_per_page_in:
            warnings.append(f"Lombada estimada: {profile.spine_in(rounded, paper) * 25.4:.1f} mm.")

        ops_for_profile = plan_interior(
            planned_paths,
            include_title_page=include_title_page,
            blank_verso=blank_verso,
            include_belongs_to_page=False,
            include_color_test_page=False,
            profile=profile,
            rtl=rtl,
            matter=matter,
        )
        try:
            adjustments = interior_adjustments(ops_for_profile, cfg, profile, rtl=rtl)
        except (OSError, ValueError):
            adjustments = []
        warnings.extend(describe_adjustment(adj) for adj in adjustments)
        warnings.extend(profile.notes)

        trim_w, trim_h = cfg.trim_size_in
        for fp in ready_paths:
            try:
                with Image.open(fp) as image:
                    width, height = image.size
                if min(width / trim_w, height / trim_h) < 300:
                    warnings.append(
                        f"{fp.name} tem menos de 300 pixels por polegada no tamanho de impressão."
                    )
            except OSError:
                continue

    warnings.extend(extra_warnings)
    interior_errors = errors.copy()

    pub_pages = publishable_pages(profile, rounded)
    geo = cover_geometry(
        cfg.trim_size_in, profile.spine_in(pub_pages, paper), profile.bleed_in, rtl=rtl
    )
    if not cover_ready:
        errors.append("Gere a capa para montar a capa completa (contracapa e lombada).")
    if profile.has_spine:
        if spine_text_allowed(profile, pub_pages, geo):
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
        off_standard_pages=[],
        interior_errors=interior_errors,
        errors=errors,
        warnings=warnings,
    )


# -- prose preflight & page count ----------------------------------------------------
def count_prose_pages(
    *,
    title: str,
    author: str,
    chapters: Sequence[dict[str, Any]],
    trim: str,
    font_size_pt: float,
    isbn: str,
    dedication: str,
    open_on_recto: bool,
    **matter: Any,
) -> int:
    """Pages of the typeset book; ``matter`` takes the same extras as ``compose_prose_pdf``."""
    if not chapters:
        return 0
    counts: list[int] = []
    compose_prose_pdf(
        title=title,
        author=author,
        chapters=chapters,
        trim=trim,
        font_size_pt=font_size_pt,
        isbn=isbn,
        dedication=dedication,
        open_on_recto=open_on_recto,
        page_count_out=counts,
        **matter,
    )
    return counts[0] if counts else 0


def compute_prose_preflight(
    *,
    total_chapters: int,
    completed_chapters: int,
    physical_pages: int,
    size_key: str,
    trim_in: tuple[float, float],
    profile: PrintProfile,
    paper: str,
    cover_ready: bool,
    pdfx: PdfxConverter,
    extra_warnings: Sequence[str] = (),
) -> Preflight:
    errors: list[str] = []
    warnings: list[str] = []

    if total_chapters == 0:
        errors.append("Adicione pelo menos um capítulo antes de exportar para gráfica.")
    elif completed_chapters < total_chapters:
        errors.append("Há capítulos pendentes ou em branco.")

    rounded = profile.padded_pages(physical_pages) if physical_pages > 0 else 0
    if rounded < profile.min_pages:
        errors.append(
            f"{profile.name} exige pelo menos {profile.min_pages} páginas. "
            f"Contagem prevista: {rounded}."
        )
    if rounded > profile.max_pages:
        errors.append(
            f"{profile.name} aceita no máximo {profile.max_pages} páginas. "
            f"Contagem prevista: {rounded}."
        )
    if rounded > physical_pages:
        warnings.append(
            f"{rounded - physical_pages} página(s) em branco serão adicionadas para fechar "
            f"múltiplo de {profile.page_multiple}."
        )
    if profile.supported_sizes and size_key not in profile.supported_sizes:
        errors.append(f"O formato escolhido não é um tamanho padrão de {profile.name}.")

    gutter = profile.gutter_in(max(1, rounded))
    warnings.append(
        f"Margem interna (lombada) de {gutter * 25.4:.1f} mm para {rounded} páginas; "
        f"externa de {profile.outside(False) * 25.4:.1f} mm."
    )
    if profile.spine_per_page_in:
        warnings.append(f"Lombada estimada: {profile.spine_in(rounded, paper) * 25.4:.1f} mm.")
    warnings.extend(profile.notes)
    warnings.extend(extra_warnings)

    interior_errors = errors.copy()
    pub_pages = publishable_pages(profile, rounded)
    geo = cover_geometry(trim_in, profile.spine_in(pub_pages, paper), profile.bleed_in, rtl=False)
    if not cover_ready:
        errors.append("Gere a capa para montar a capa completa (contracapa e lombada).")
    if profile.has_spine:
        if spine_text_allowed(profile, pub_pages, geo):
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
        adjusted_pages=[],
        off_standard_pages=[],
        interior_errors=interior_errors,
        errors=errors,
        warnings=warnings,
    )


# -- PDF/X & wrap cover export -------------------------------------------------------
def finish_pdf_bytes(
    pdf_bytes: bytes,
    name: str,
    *,
    pdfx: PdfxConverter | None,
    mode: ColorMode,
    title: str,
) -> tuple[bytes, str]:
    if pdfx is None:
        return pdf_bytes, name
    with tempfile.TemporaryDirectory(prefix="book-studio-pdfx-") as tmp:
        src = Path(tmp) / "in.pdf"
        dst = Path(tmp) / "out-x.pdf"
        src.write_bytes(pdf_bytes)
        pdfx.convert(src, dst, mode=mode, title=title)
        return dst.read_bytes(), name.replace(".pdf", "-pdfx.pdf")


def build_wrap_cover_pdf(
    *,
    cover_bytes: bytes,
    trim_in: tuple[float, float],
    interior_pages: int,
    profile: PrintProfile,
    paper: str,
    title: str,
    author: str = "",
    author_bio: str = "",
    synopsis: str = "",
    rtl: bool = False,
    pdfx: PdfxConverter | None = None,
    language: str = "en",
) -> tuple[bytes, str]:
    pages = publishable_pages(profile, interior_pages)
    geo = cover_geometry(trim_in, profile.spine_in(pages, paper), profile.bleed_in, rtl=rtl)
    with tempfile.TemporaryDirectory(prefix="book-studio-cover-") as tmp:
        root = Path(tmp)
        cover_path = root / "cover.png"
        cover_path.write_bytes(cover_bytes)
        out_path = root / "cover.pdf"
        compose_cover_pdf(
            out_path,
            cover_path,
            geo,
            title=title,
            author=author,
            author_bio=author_bio,
            synopsis=synopsis,
            publisher_logo=publisher_logo("horizontal"),
            spine_text=spine_text_allowed(profile, pages, geo),
            barcode_area=profile.id == "kdp_paperback",
            language=language,
        )
        raw = out_path.read_bytes()
    return finish_pdf_bytes(
        raw,
        f"{slug(title)}-capa.pdf",
        pdfx=pdfx,
        mode="cmyk",
        title=title,
    )


# -- cover generation helper for puzzles / comics / prose ----------------------------
def generate_cover_png(
    *,
    title: str,
    kind_label: str,
    synopsis: str,
    custom_prompt: str,
    style_prompt: str,
    language: str,
    provider_name: str,
    model: str | None,
    trim_in: tuple[float, float],
    bleed_in: float = 0.125,
    style_reference: bytes | None = None,
    references: list[tuple[str, bytes]] | None = None,
) -> tuple[bytes, str, str | None]:
    """Generates a full-bleed cover PNG using the configured image provider."""
    default_prov, default_model = default_image_provider()
    chosen_provider = provider_name.strip() or default_prov
    chosen_model = model or (default_model if chosen_provider == default_prov else None)
    target_px = (
        round((trim_in[0] + 2 * bleed_in) * 300),
        round((trim_in[1] + 2 * bleed_in) * 300),
    )
    parts = [
        f"Professional full-color book cover illustration for a {kind_label} titled '{title}'.",
        f"Language of cover lettering: {language}.",
    ]
    if synopsis.strip():
        parts.append(f"Book synopsis / theme: {synopsis.strip()}")
    if style_prompt.strip():
        parts.append(f"Visual style: {style_prompt.strip()}")
    if custom_prompt.strip():
        parts.append(f"Author art direction: {custom_prompt.strip()}")
    parts.append(
        f"Include the book title '{title}' cleanly integrated into the upper third of the cover "
        "in legible, balanced display typography. Keep the title entirely inside a print safe zone: "
        "at least 10% of the width from the left/right edges and 8% of the height from the "
        "top/bottom edges, breaking long titles into lines. Full-bleed artwork, no mockups, no 3D book "
        "angles, no watermarks, no barcode."
    )
    prompt = "\n\n".join(parts)
    img = generate_matching(
        get_provider(chosen_provider, chosen_model),
        prompt,
        target_size=target_px,
        negative_prompt="3d book mockup, spine, barcode, watermark, blurry text, spelling errors",
        references=references or None,
        style_reference=style_reference,
    )
    fitted = fit_color_to_page(img, target_px)
    buf = io.BytesIO()
    fitted.save(buf, format="PNG")
    return buf.getvalue(), chosen_provider, chosen_model


class NoPdfx:
    def available(self) -> bool:
        return False

    def convert(
        self, src: Path, dst: Path, *, mode: ColorMode, title: str
    ) -> Path:  # pragma: no cover
        raise InvalidInputError("PDF/X indisponível")


__all__ = [
    "COVER_BLOCK",
    "CancelRequestedError",
    "CoverGeometryOut",
    "CoverIn",
    "CoverOut",
    "CoverState",
    "ExportWhat",
    "NoPdfx",
    "PauseRequestedError",
    "Preflight",
    "book_config_for",
    "build_cover_geometry_out",
    "build_wrap_cover_pdf",
    "compute_image_preflight",
    "compute_prose_preflight",
    "count_prose_pages",
    "ensure_cover_state",
    "finish_pdf_bytes",
    "generate_cover_png",
    "publishable_pages",
    "publisher_logo",
    "resolve_page_size",
    "resolve_profile",
    "save_cover_state",
    "set_cover_art_block",
    "slug",
    "spine_text_allowed",
]
