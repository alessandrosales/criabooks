"""Print-ready B&W page and answer-key renderers for procedural puzzles.

Pure PIL rendering with no dependency on ``kinds`` so ``production`` remains
independent of plugin internals (ADR-0012).
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from typing import Any

from PIL import Image, ImageDraw

from book_studio.production.domain.caption import _font, _wrap

PAGE_W = 1650  # 5.5 in @ 300 dpi (clean proportion for 6x9 / 8.5x11)
PAGE_H = 2250
MARGIN = 120
INK = (20, 20, 20)
MUTED = (95, 95, 95)
CLUE_BG = (232, 236, 235)
BLOCK_BG = (32, 36, 36)
HIGHLIGHT_FILL = (210, 235, 230)
HIGHLIGHT_OUTLINE = (24, 92, 86)


def _to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


def render_word_search_page(
    *,
    title: str,
    subtitle: str,
    grid: Sequence[Sequence[str]],
    words: Sequence[str],
    solution_paths: Sequence[Sequence[tuple[int, int]]] | None = None,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders a word-search puzzle page (or its answer key when ``solution_paths`` is provided)."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Header
    title_font = _font(58, "sans")
    sub_font = _font(32, "sans")
    draw.text((MARGIN, MARGIN), title, fill=INK, font=title_font)
    if subtitle:
        draw.text((MARGIN, MARGIN + 72), subtitle, fill=MUTED, font=sub_font)

    # Grid geometry
    n = max(1, len(grid))
    grid_top = MARGIN + 150
    word_bank_h = 460 if words else 80
    avail_w = width - 2 * MARGIN
    avail_h = height - grid_top - MARGIN - word_bank_h
    grid_px = min(avail_w, avail_h)
    cell = grid_px / n
    grid_left = (width - grid_px) / 2

    # Solution highlight bands underneath letters
    if solution_paths:
        for path in solution_paths:
            if not path:
                continue
            r0, c0 = path[0]
            r1, c1 = path[-1]
            x0 = grid_left + (c0 + 0.5) * cell
            y0 = grid_top + (r0 + 0.5) * cell
            x1 = grid_left + (c1 + 0.5) * cell
            y1 = grid_top + (r1 + 0.5) * cell
            band = max(10, int(cell * 0.62))
            draw.line((x0, y0, x1, y1), fill=HIGHLIGHT_FILL, width=band)
            radius = band / 2
            for cx, cy in ((x0, y0), (x1, y1)):
                draw.ellipse(
                    (cx - radius, cy - radius, cx + radius, cy + radius),
                    fill=HIGHLIGHT_FILL,
                )

    # Outer border
    draw.rectangle(
        (grid_left, grid_top, grid_left + grid_px, grid_top + grid_px),
        outline=INK,
        width=4,
    )

    # Subtle inner grid lines
    for i in range(1, n):
        x = grid_left + i * cell
        y = grid_top + i * cell
        draw.line((x, grid_top, x, grid_top + grid_px), fill=(215, 215, 215), width=1)
        draw.line((grid_left, y, grid_left + grid_px, y), fill=(215, 215, 215), width=1)

    # Letters
    letter_font = _font(max(18, int(cell * 0.56)), "mono")
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            cx = grid_left + (c + 0.5) * cell
            cy = grid_top + (r + 0.5) * cell
            draw.text((cx, cy), ch, fill=INK, font=letter_font, anchor="mm")

    # Word bank in 3 clean columns
    if words:
        bank_top = grid_top + grid_px + 65
        draw.line(
            (MARGIN, bank_top - 22, width - MARGIN, bank_top - 22), fill=(200, 200, 200), width=2
        )
        cols = 3 if len(words) > 8 else 2
        col_w = (width - 2 * MARGIN) / cols
        word_font = _font(32, "sans")
        per_col = (len(words) + cols - 1) // cols
        for idx, word in enumerate(words):
            col_idx = idx // per_col
            row_idx = idx % per_col
            wx = MARGIN + col_idx * col_w
            wy = bank_top + row_idx * 48
            if wy + 40 < height - MARGIN // 2:
                draw.text((wx, wy), f"• {word}", fill=INK, font=word_font)

    return _to_png_bytes(img)


def _draw_arrow(
    draw: ImageDraw.ImageDraw,
    arrow: str,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
) -> None:
    """Draws a crisp directional indicator along the edge of a clue cell."""
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    size = max(5.0, min(x1 - x0, y1 - y0) * 0.11)
    if arrow == "right":
        pts = [(x1 - size * 1.4, cy - size), (x1 - 3, cy), (x1 - size * 1.4, cy + size)]
        draw.polygon(pts, fill=INK)
    elif arrow == "down":
        pts = [(cx - size, y1 - size * 1.4), (cx, y1 - 3), (cx + size, y1 - size * 1.4)]
        draw.polygon(pts, fill=INK)
    elif arrow == "down_right":
        # Small L-shaped indicator pointing down then right
        px, py = x0 + size * 1.2, y1 - size * 1.4
        draw.line((px, py - size, px, py, px + size * 1.5, py), fill=INK, width=2)
    elif arrow == "right_down":
        px, py = x1 - size * 1.4, y0 + size * 1.2
        draw.line((px - size, py, px, py, px, py + size * 1.5), fill=INK, width=2)


def render_crossword_page(
    *,
    title: str,
    subtitle: str,
    grid: Sequence[Sequence[dict[str, Any]]],
    show_solution: bool = False,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders a Brazilian direct crossword ("cruzadas diretas") page or its answer key."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    title_font = _font(56, "sans")
    sub_font = _font(30, "sans")
    draw.text((MARGIN, MARGIN), title, fill=INK, font=title_font)
    if subtitle:
        draw.text((MARGIN, MARGIN + 70), subtitle, fill=MUTED, font=sub_font)

    rows = max(1, len(grid))
    cols = max(1, len(grid[0]) if grid else 1)
    grid_top = MARGIN + 150
    avail_w = width - 2 * MARGIN
    avail_h = height - grid_top - MARGIN
    cell = min(avail_w / cols, avail_h / rows)
    grid_w = cell * cols
    grid_h = cell * rows
    grid_left = (width - grid_w) / 2

    letter_font = _font(max(18, int(cell * 0.56)), "sans")

    for r, row in enumerate(grid):
        for c, cell_data in enumerate(row):
            x0 = grid_left + c * cell
            y0 = grid_top + r * cell
            x1 = x0 + cell
            y1 = y0 + cell
            kind = cell_data.get("kind", "block")

            if kind == "block":
                draw.rectangle((x0, y0, x1, y1), fill=BLOCK_BG, outline=INK, width=2)
            elif kind == "letter":
                draw.rectangle((x0, y0, x1, y1), fill=(255, 255, 255), outline=INK, width=2)
                if show_solution:
                    ch = str(cell_data.get("char", ""))
                    if ch:
                        draw.text(
                            ((x0 + x1) / 2, (y0 + y1) / 2),
                            ch,
                            fill=HIGHLIGHT_OUTLINE,
                            font=letter_font,
                            anchor="mm",
                        )
            elif kind == "clue":
                draw.rectangle((x0, y0, x1, y1), fill=CLUE_BG, outline=INK, width=2)
                clues = cell_data.get("clues") or []
                if len(clues) == 1:
                    _draw_clue_box(draw, clues[0], x0, y0, x1, y1)
                elif len(clues) >= 2:
                    mid_y = (y0 + y1) / 2
                    draw.line((x0 + 3, mid_y, x1 - 3, mid_y), fill=INK, width=2)
                    _draw_clue_box(draw, clues[0], x0, y0, x1, mid_y)
                    _draw_clue_box(draw, clues[1], x0, mid_y, x1, y1)

    draw.rectangle(
        (grid_left, grid_top, grid_left + grid_w, grid_top + grid_h), outline=INK, width=4
    )
    return _to_png_bytes(img)


def _draw_clue_box(
    draw: ImageDraw.ImageDraw,
    clue: dict[str, Any],
    x0: float,
    y0: float,
    x1: float,
    y1: float,
) -> None:
    text = str(clue.get("text", "")).strip()
    arrow = str(clue.get("arrow", "right"))
    pad = max(4.0, (x1 - x0) * 0.06)
    box_w = max(12.0, (x1 - x0) - 2 * pad - 8)
    box_h = max(12.0, (y1 - y0) - 2 * pad)

    # Fit clue text cleanly inside the cell with readable minimum size
    size = max(11, int(min(box_h * 0.34, (x1 - x0) * 0.16)))
    lines: list[str] = [text]
    font = _font(size, "sans")
    while size >= 10:
        font = _font(size, "sans")
        lines = _wrap(draw, text, font, box_w)
        total_h = len(lines) * size * 1.18
        if total_h <= box_h:
            break
        size -= 1

    line_h = size * 1.15
    start_y = y0 + (y1 - y0 - len(lines) * line_h) / 2
    for idx, line in enumerate(lines[:4]):
        draw.text(
            ((x0 + x1) / 2 - 2, start_y + idx * line_h),
            line,
            fill=INK,
            font=font,
            anchor="mt",
        )
    _draw_arrow(draw, arrow, x0, y0, x1, y1)
