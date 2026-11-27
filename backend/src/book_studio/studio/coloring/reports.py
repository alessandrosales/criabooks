"""Reading and line-weight reports (ported from v1 ``web/reading.py``, ``web/line_check.py``)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from book_studio.kinds.plugins.coloring_book.brief import structure_for_category
from book_studio.kinds.plugins.coloring_book.standards import (
    LineStandard,
    caption_word_cap,
    count_words,
    nominal_caption_pt,
    pt_from_px,
    ratio_for_pt,
    reading_standard,
)
from book_studio.production.application.rendering import (
    MAX_THICKEN_MM,
    caption_font_px,
    thicken_px_needed,
)
from book_studio.studio.coloring.book import Book, PageState
from book_studio.studio.coloring.pipeline import standard_for


class PageReadingIssue(BaseModel):
    index: int
    words: int
    font_pt: float | None = None
    problems: list[str] = Field(default_factory=list)


class ReadingReport(BaseModel):
    age_band: str
    age_label: str
    age_assumed: bool
    structure: str
    word_cap: int
    font_min_pt: float
    font_target_pt: float
    caption_enabled: bool
    nominal_pt: float
    recommended_ratio: float
    font_ok: bool
    pages: list[PageReadingIssue] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def reading_report(book: Book) -> ReadingReport:
    cfg = book.config()
    caption = book.caption_config()
    standard = reading_standard(book.story_brief, book.category, book.preset_id)
    word_cap = caption_word_cap(standard, book.page_layout)
    width_in, height_in = cfg.trim_size_in
    target_px = (round(width_in * cfg.dpi), round(height_in * cfg.dpi))
    nominal = nominal_caption_pt(caption.font_size_ratio, width_in)
    recommended = ratio_for_pt(standard.font_target_pt, width_in)
    font_ok = (not caption.enabled) or nominal >= standard.font_min_pt
    pages: list[PageReadingIssue] = []
    for page in book.pages:
        text = page.caption_text.strip()
        if not text:
            continue
        words = count_words(text)
        problems: list[str] = []
        if words > word_cap:
            problems.append(f"{words} palavras (limite {word_cap})")
        font_pt: float | None = None
        if caption.enabled:
            font_pt = round(pt_from_px(caption_font_px(text, caption, target_px), cfg.dpi), 1)
            if font_pt < nominal - 0.5 and font_pt < standard.font_min_pt:
                problems.append(
                    f"texto encolhe para {font_pt:g} pt para caber na faixa "
                    f"(mínimo {standard.font_min_pt:g} pt)"
                )
        if problems:
            pages.append(
                PageReadingIssue(index=page.index, words=words, font_pt=font_pt, problems=problems)
            )
    warnings: list[str] = []
    if caption.enabled and not font_ok:
        warnings.append(
            f"A fonte das legendas sai com {nominal:g} pt; para {standard.label} o mínimo é "
            f"{standard.font_min_pt:g} pt (ideal {standard.font_target_pt:g} pt)."
        )
    warnings.extend(f"Página {i.index}: " + "; ".join(i.problems) + "." for i in pages)
    return ReadingReport(
        age_band=standard.age_band,
        age_label=standard.label,
        age_assumed=not book.story_brief.age_band,
        structure=structure_for_category(book.category),
        word_cap=word_cap,
        font_min_pt=standard.font_min_pt,
        font_target_pt=standard.font_target_pt,
        caption_enabled=caption.enabled,
        nominal_pt=nominal,
        recommended_ratio=recommended,
        font_ok=font_ok,
        pages=pages,
        warnings=warnings,
    )


class PageLineStatus(BaseModel):
    index: int
    page_id: str
    main_line_mm: float | None
    detail_line_mm: float | None
    tiny_regions: int | None
    fixed_px: int = 0
    status: str  # ok | thin | thick | busy_areas | unmeasured
    fixable: bool = False
    problems: list[str] = Field(default_factory=list)


class LineReport(BaseModel):
    standard: str
    label: str
    line_min_mm: float
    line_max_mm: float
    min_region_mm: float
    tiny_region_allowance: int
    pages: list[PageLineStatus] = Field(default_factory=list)
    unmeasured: int = 0
    off_standard: list[int] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def _page_status(std: LineStandard, page: PageState, dpi: int) -> PageLineStatus:
    if page.line_main_mm is None and page.tiny_regions is None:
        return PageLineStatus(
            index=page.index,
            page_id=page.id,
            main_line_mm=None,
            detail_line_mm=None,
            tiny_regions=None,
            status="unmeasured",
        )
    problems: list[str] = []
    status = "ok"
    fixable = False
    main = page.line_main_mm
    if main is not None and main < std.line_min_mm:
        status = "thin"
        fixable = thicken_px_needed(main, std.line_min_mm, dpi, MAX_THICKEN_MM) > 0
        hint = "" if fixable else " (diferença grande: gere a página de novo)"
        problems.append(f"traço de {main:g} mm, abaixo de {std.line_min_mm:g} mm{hint}")
    elif main is not None and main > std.line_max_mm * 1.25:
        status = "thick"
        problems.append(f"traço de {main:g} mm, mais grosso que {std.line_max_mm:g} mm do estilo")
    if page.tiny_regions is not None and page.tiny_regions > std.tiny_region_allowance:
        if status == "ok":
            status = "busy_areas"
        problems.append(
            f"{page.tiny_regions} áreas menores que {std.min_region_mm:g} mm "
            f"(até {std.tiny_region_allowance} é normal)"
        )
    return PageLineStatus(
        index=page.index,
        page_id=page.id,
        main_line_mm=main,
        detail_line_mm=page.line_detail_mm,
        tiny_regions=page.tiny_regions,
        fixed_px=page.line_fixed_px,
        status=status,
        fixable=fixable,
        problems=problems,
    )


def line_report(book: Book) -> LineReport:
    std = standard_for(book)
    dpi = book.config().dpi
    statuses = [_page_status(std, p, dpi) for p in book.pages if p.status == "done"]
    warnings = [f"Página {s.index}: " + "; ".join(s.problems) + "." for s in statuses if s.problems]
    unmeasured = sum(s.status == "unmeasured" for s in statuses)
    if unmeasured:
        warnings.append(f"{unmeasured} página(s) ainda sem análise de traço.")
    return LineReport(
        standard=std.key,
        label=std.label,
        line_min_mm=std.line_min_mm,
        line_max_mm=std.line_max_mm,
        min_region_mm=std.min_region_mm,
        tiny_region_allowance=std.tiny_region_allowance,
        pages=statuses,
        unmeasured=unmeasured,
        off_standard=[s.index for s in statuses if s.problems],
        warnings=warnings,
    )
