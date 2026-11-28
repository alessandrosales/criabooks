"""Print-ready B&W page and answer-key renderers for Fase 4 activity puzzles.

Covers maze, dot-to-dot, sudoku, and cryptogram with pure PIL rendering.
"""

from __future__ import annotations

import io
import math
from collections.abc import Sequence
from typing import Any

from PIL import Image, ImageDraw

from book_studio.production.domain.caption import _font
from book_studio.production.domain.puzzle_render import (
    HIGHLIGHT_OUTLINE,
    INK,
    MARGIN,
    MUTED,
    PAGE_H,
    PAGE_W,
)


def _to_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


def _header(draw: ImageDraw.ImageDraw, title: str, subtitle: str) -> int:
    draw.text((MARGIN, MARGIN), title, fill=INK, font=_font(56, "sans"))
    if subtitle:
        draw.text((MARGIN, MARGIN + 70), subtitle, fill=MUTED, font=_font(30, "sans"))
    return MARGIN + 150


def render_maze_page(
    *,
    title: str,
    subtitle: str,
    cells: Sequence[Sequence[dict[str, Any]]],
    solution: Sequence[Sequence[int]] | None = None,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders a perfect maze page (and optionally overlays the unique solution path)."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    top = _header(draw, title, subtitle)

    rows = max(1, len(cells))
    cols = max(1, len(cells[0]) if cells else 1)
    avail_w = width - 2 * MARGIN
    avail_h = height - top - MARGIN
    cell_px = min(avail_w / cols, avail_h / rows)
    grid_w = cell_px * cols
    grid_h = cell_px * rows
    left = (width - grid_w) / 2
    grid_top = top + (avail_h - grid_h) / 2

    if solution and len(solution) >= 2:
        pts = [(left + (c + 0.5) * cell_px, grid_top + (r + 0.5) * cell_px) for r, c in solution]
        draw.line(pts, fill=HIGHLIGHT_OUTLINE, width=max(5, int(cell_px * 0.22)), joint="curve")

    wall_w = max(3, int(cell_px * 0.08))
    for r, row in enumerate(cells):
        for c, cell in enumerate(row):
            x0 = left + c * cell_px
            y0 = grid_top + r * cell_px
            x1 = x0 + cell_px
            y1 = y0 + cell_px
            if cell.get("n"):
                draw.line((x0, y0, x1, y0), fill=INK, width=wall_w)
            if cell.get("s"):
                draw.line((x0, y1, x1, y1), fill=INK, width=wall_w)
            if cell.get("w"):
                draw.line((x0, y0, x0, y1), fill=INK, width=wall_w)
            if cell.get("e"):
                draw.line((x1, y0, x1, y1), fill=INK, width=wall_w)

    return _to_png(img)


def _inside(poly: Sequence[tuple[float, float]], x: float, y: float) -> bool:
    ins = False
    j = len(poly) - 1
    for i, (xi, yi) in enumerate(poly):
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            ins = not ins
        j = i
    return ins


def _label_pos(
    coords: Sequence[tuple[float, float]], i: int, dist: float, closed: bool
) -> tuple[float, float]:
    """Numeral anchor: pushed to the outside of the outline, away from the dot's neighbours."""
    n = len(coords)
    cx, cy = coords[i]
    px, py = coords[(i - 1) % n] if closed or i > 0 else coords[i]
    nx_, ny_ = coords[(i + 1) % n] if closed or i < n - 1 else coords[i]
    tx, ty = nx_ - px, ny_ - py
    norm = math.hypot(tx, ty) or 1.0
    ox, oy = -ty / norm, tx / norm
    a = (cx + ox * dist, cy + oy * dist)
    b = (cx - ox * dist, cy - oy * dist)
    if not closed:
        return a
    a_out = not _inside(coords, *a)
    b_out = not _inside(coords, *b)
    if a_out and not b_out:
        return a
    if b_out and not a_out:
        return b
    return a


def render_dot_to_dot_page(
    *,
    title: str,
    subtitle: str,
    points: Sequence[dict[str, Any]],
    closed: bool = True,
    show_solution: bool = False,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders numbered non-overlapping dots (and connects them on the answer key)."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    top = _header(draw, title, subtitle)

    avail_w = width - 2 * MARGIN
    avail_h = height - top - MARGIN
    side = min(avail_w, avail_h)
    left = (width - side) / 2
    box_top = top + (avail_h - side) / 2

    coords = [(left + float(p["x"]) * side, box_top + float(p["y"]) * side) for p in points]

    if show_solution and len(coords) >= 2:
        poly = [*coords, coords[0]] if closed else coords
        draw.line(poly, fill=HIGHLIGHT_OUTLINE, width=6, joint="curve")

    num_font = _font(26, "sans")
    r_dot = 9
    for i, (pt, (cx, cy)) in enumerate(zip(points, coords, strict=True)):
        draw.ellipse((cx - r_dot, cy - r_dot, cx + r_dot, cy + r_dot), fill=INK)
        lx, ly = _label_pos(coords, i, 26, closed)
        draw.text((lx, ly), str(pt["index"]), fill=INK, font=num_font, anchor="mm")

    return _to_png(img)


def render_sudoku_page(
    *,
    title: str,
    subtitle: str,
    puzzle: Sequence[Sequence[int]],
    solution: Sequence[Sequence[int]] | None = None,
    show_solution: bool = False,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders a crisp 9x9 Sudoku grid (with 3x3 heavy dividers)."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    top = _header(draw, title, subtitle)

    avail_w = width - 2 * MARGIN
    avail_h = height - top - MARGIN
    side = min(avail_w, avail_h) * 0.88
    cell = side / 9
    left = (width - side) / 2
    grid_top = top + (avail_h - side) / 2

    num_font = _font(max(24, int(cell * 0.58)), "sans")
    for r in range(9):
        for c in range(9):
            given = puzzle[r][c]
            val = solution[r][c] if (show_solution and solution) else given
            if val:
                cx = left + (c + 0.5) * cell
                cy = grid_top + (r + 0.5) * cell
                color = INK if given else HIGHLIGHT_OUTLINE
                draw.text((cx, cy), str(val), fill=color, font=num_font, anchor="mm")

    for i in range(10):
        w = 7 if i % 3 == 0 else 2
        x = left + i * cell
        y = grid_top + i * cell
        draw.line((x, grid_top, x, grid_top + side), fill=INK, width=w)
        draw.line((left, y, left + side, y), fill=INK, width=w)

    return _to_png(img)


def render_cryptogram_page(
    *,
    title: str,
    subtitle: str,
    ciphertext: str,
    plaintext: str,
    attribution: str,
    hints: dict[str, str],
    show_solution: bool = False,
    width: int = PAGE_W,
    height: int = PAGE_H,
) -> bytes:
    """Renders an Aristocrat cryptogram with write-in blanks and cipher letters beneath."""
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    top = _header(draw, title, subtitle)

    cell_w = 54
    row_h = 130
    max_per_row = max(10, (width - 2 * MARGIN) // cell_w)

    # Word-wrap ciphertext + plaintext together so words never break mid-line
    c_words = ciphertext.split(" ")
    p_words = plaintext.split(" ")
    lines: list[tuple[str, str]] = []
    cur_c, cur_p = "", ""
    for cw, pw in zip(c_words, p_words, strict=True):
        trial_c = f"{cur_c} {cw}".strip()
        trial_p = f"{cur_p} {pw}".strip()
        if not cur_c or len(trial_c) <= max_per_row:
            cur_c, cur_p = trial_c, trial_p
        else:
            lines.append((cur_c, cur_p))
            cur_c, cur_p = cw, pw
    if cur_c:
        lines.append((cur_c, cur_p))

    cipher_font = _font(32, "mono")
    answer_font = _font(38, "sans")
    y = top + 60
    for c_line, p_line in lines:
        x = float(MARGIN)
        for c_ch, p_ch in zip(c_line, p_line, strict=True):
            if c_ch.isalpha():
                draw.line((x + 6, y + 48, x + cell_w - 6, y + 48), fill=INK, width=3)
                draw.text((x + cell_w / 2, y + 76), c_ch, fill=MUTED, font=cipher_font, anchor="mm")
                shown = p_ch if show_solution else hints.get(c_ch, "")
                if shown:
                    color = HIGHLIGHT_OUTLINE if (show_solution and c_ch not in hints) else INK
                    draw.text(
                        (x + cell_w / 2, y + 22), shown, fill=color, font=answer_font, anchor="mm"
                    )
            elif c_ch != " ":
                draw.text((x + cell_w / 2, y + 28), c_ch, fill=INK, font=answer_font, anchor="mm")
            x += cell_w
        y += row_h

    if attribution:
        draw.text((MARGIN, y + 30), f"— {attribution}", fill=MUTED, font=_font(30, "sans"))

    if hints and not show_solution:
        hint_str = "Dicas: " + "   ".join(f"{k} = {v}" for k, v in sorted(hints.items()))
        draw.text((MARGIN, height - MARGIN - 50), hint_str, fill=INK, font=_font(30, "sans"))

    return _to_png(img)
