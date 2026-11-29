"""Public rendering API of the production context: line art, line QA, captions, PDF, cover.

Other contexts and the studio import from here, never from ``production.domain`` directly.
"""

from book_studio.production.domain.activity_render import (
    render_cryptogram_page,
    render_dot_to_dot_page,
    render_maze_page,
    render_sudoku_page,
)
from book_studio.production.domain.caption import (
    caption_band_height,
    caption_font_px,
    draw_caption,
    render_text_page,
)
from book_studio.production.domain.comics_render import (
    PANEL_LAYOUTS,
    apply_screentone,
    compose_comic_page,
    compose_webtoon_strip,
    panel_rects,
    panel_size,
)
from book_studio.production.domain.cover import CoverGeometry, compose_cover_pdf, cover_geometry
from book_studio.production.domain.epub_fxl import compose_epub_fxl
from book_studio.production.domain.epub_pages import back_matter as epub_back_matter
from book_studio.production.domain.epub_pages import front_matter as epub_front_matter
from book_studio.production.domain.epub_reflow import compose_epub_reflow
from book_studio.production.domain.fonts import missing_font
from book_studio.production.domain.line_art import (
    crop_content,
    fit_color_to_page,
    ink_ratio,
    prepare_page,
    score_line_art,
    to_line_art,
)
from book_studio.production.domain.line_qa import (
    AUTO_THICKEN_MM,
    MAX_THICKEN_MM,
    LineMetrics,
    auto_thicken,
    caption_rows,
    measure_line_art,
    thicken,
    thicken_px_needed,
)
from book_studio.production.domain.matter import (
    DEFAULT_IMPRINT,
    BookMatter,
    CopyrightInfo,
    TextPage,
)
from book_studio.production.domain.pdf import (
    PageAdjustment,
    PageOp,
    compose_pdf,
    content_bbox_in,
    describe_adjustment,
    interior_adjustments,
    plan_interior,
)
from book_studio.production.domain.print_profile import page_margins
from book_studio.production.domain.prose_pdf import compose_prose_pdf
from book_studio.production.domain.puzzle_render import (
    render_crossword_page,
    render_word_search_page,
)
from book_studio.production.domain.stationery_render import (
    PAPERCRAFT_LABELS,
    PAPERCRAFT_MODELS,
    PLANNER_TEMPLATES,
    papercraft_model_for,
    planner_template_for,
    render_papercraft_page,
    render_planner_page,
)

__all__ = [
    "AUTO_THICKEN_MM",
    "DEFAULT_IMPRINT",
    "MAX_THICKEN_MM",
    "PANEL_LAYOUTS",
    "PAPERCRAFT_LABELS",
    "PAPERCRAFT_MODELS",
    "PLANNER_TEMPLATES",
    "BookMatter",
    "CopyrightInfo",
    "CoverGeometry",
    "LineMetrics",
    "PageAdjustment",
    "PageOp",
    "TextPage",
    "apply_screentone",
    "auto_thicken",
    "caption_band_height",
    "caption_font_px",
    "caption_rows",
    "compose_comic_page",
    "compose_cover_pdf",
    "compose_epub_fxl",
    "compose_epub_reflow",
    "compose_pdf",
    "compose_prose_pdf",
    "compose_webtoon_strip",
    "content_bbox_in",
    "cover_geometry",
    "crop_content",
    "describe_adjustment",
    "draw_caption",
    "epub_back_matter",
    "epub_front_matter",
    "fit_color_to_page",
    "ink_ratio",
    "interior_adjustments",
    "measure_line_art",
    "missing_font",
    "page_margins",
    "panel_rects",
    "panel_size",
    "papercraft_model_for",
    "plan_interior",
    "planner_template_for",
    "prepare_page",
    "render_crossword_page",
    "render_cryptogram_page",
    "render_dot_to_dot_page",
    "render_maze_page",
    "render_papercraft_page",
    "render_planner_page",
    "render_sudoku_page",
    "render_text_page",
    "render_word_search_page",
    "score_line_art",
    "thicken",
    "thicken_px_needed",
    "to_line_art",
]
