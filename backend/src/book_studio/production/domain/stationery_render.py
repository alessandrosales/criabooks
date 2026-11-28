"""Planner/journal pages and papercraft templates (pure PIL, print-ready B&W).

Planner templates: monthly calendar, weekly spread, daily schedule, habit tracker, lined,
dot grid and journal prompt. Papercraft models: cube, box (rectangular prism) and square
pyramid, with solid cut lines, dashed fold lines and glue tabs.
"""

from __future__ import annotations

import calendar
import io
import math
from collections.abc import Sequence

from PIL import Image, ImageDraw

from book_studio.production.domain.caption import _font, _wrap
from book_studio.production.domain.puzzle_render import INK, MARGIN, MUTED, PAGE_H, PAGE_W

LIGHT = (175, 175, 175)
FAINT = (215, 215, 215)

PLANNER_TEMPLATES = (
    "monthly",
    "weekly",
    "daily",
    "habit_tracker",
    "lined",
    "dot_grid",
    "journal",
)
PAPERCRAFT_MODELS = ("cube", "box", "pyramid")

WEEKDAYS_PT = ("Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb")
MONTHS_PT = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


def _page(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    img = Image.new("RGB", (PAGE_W, PAGE_H), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((MARGIN, MARGIN), title, fill=INK, font=_font(56, "sans"))
    top = MARGIN + 80
    if subtitle:
        draw.text((MARGIN, top), subtitle, fill=MUTED, font=_font(30, "sans"))
        top += 50
    return img, draw, top + 30


def _lines(draw: ImageDraw.ImageDraw, top: int, bottom: int, step: int = 70) -> None:
    y = top + step
    while y < bottom:
        draw.line((MARGIN, y, PAGE_W - MARGIN, y), fill=LIGHT, width=2)
        y += step


# -- planner -------------------------------------------------------------------------
def _monthly(draw: ImageDraw.ImageDraw, top: int, year: int, month: int) -> None:
    left, right, bottom = MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN
    col_w = (right - left) / 7
    head_h = 56
    font = _font(28, "sans")
    for i, name in enumerate(WEEKDAYS_PT):
        draw.text(
            (left + i * col_w + col_w / 2, top + 14), name, fill=MUTED, font=font, anchor="mt"
        )
    weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(year, month)
    grid_top = top + head_h
    row_h = (bottom - grid_top) / len(weeks)
    num_font = _font(30, "sans")
    for r, week in enumerate(weeks):
        for c, day in enumerate(week):
            x0, y0 = left + c * col_w, grid_top + r * row_h
            draw.rectangle((x0, y0, x0 + col_w, y0 + row_h), outline=INK, width=2)
            if day:
                draw.text((x0 + 12, y0 + 10), str(day), fill=INK, font=num_font)


def _weekly(draw: ImageDraw.ImageDraw, top: int) -> None:
    left, right, bottom = MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN
    names = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo", "Notas")
    rows = 4
    col_w = (right - left) / 2
    row_h = (bottom - top) / rows
    font = _font(30, "sans")
    for i, name in enumerate(names):
        c, r = i % 2, i // 2
        x0, y0 = left + c * col_w, top + r * row_h
        draw.rectangle((x0, y0, x0 + col_w, y0 + row_h), outline=INK, width=2)
        draw.text((x0 + 16, y0 + 12), name, fill=INK, font=font)
        y = y0 + 80
        while y < y0 + row_h - 20:
            draw.line((x0 + 16, y, x0 + col_w - 16, y), fill=FAINT, width=2)
            y += 56


def _daily(draw: ImageDraw.ImageDraw, top: float) -> None:
    left, right, bottom = MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN
    split = left + (right - left) * 0.58
    font = _font(26, "sans")
    hours = list(range(6, 23))
    step = (bottom - top) / len(hours)
    for i, hour in enumerate(hours):
        y = top + i * step
        draw.text((left, y + 8), f"{hour:02d}:00", fill=MUTED, font=font)
        draw.line((left + 100, y + step, split - 20, y + step), fill=LIGHT, width=2)
    blocks = (("Prioridades", 0.34), ("A fazer", 0.33), ("Notas", 0.33))
    y0 = float(top)
    head = _font(30, "sans")
    for label, share in blocks:
        h = (bottom - top) * share
        draw.rectangle((split, y0, right, y0 + h - 16), outline=INK, width=2)
        draw.text((split + 16, y0 + 12), label, fill=INK, font=head)
        y = y0 + 80
        while y < y0 + h - 40:
            if label == "A fazer":
                draw.rectangle((split + 18, y - 24, split + 42, y), outline=INK, width=2)
                draw.line((split + 56, y, right - 18, y), fill=FAINT, width=2)
            else:
                draw.line((split + 18, y, right - 18, y), fill=FAINT, width=2)
            y += 58
        y0 += h


def _habits(draw: ImageDraw.ImageDraw, top: int, days: int = 31, habits: int = 14) -> None:
    left, right, bottom = MARGIN, PAGE_W - MARGIN, PAGE_H - MARGIN
    name_w = 300
    col = (right - left - name_w) / days
    grid_top = top + 60
    row = min(130.0, (bottom - grid_top) / habits)
    font = _font(20, "sans")
    draw.text((left, top + 18), "Hábito", fill=MUTED, font=_font(26, "sans"))
    for d in range(days):
        x = left + name_w + d * col
        draw.text((x + col / 2, top + 30), str(d + 1), fill=MUTED, font=font, anchor="mm")
    for h in range(habits):
        y = grid_top + h * row
        draw.line((left, y + row - 10, left + name_w - 16, y + row - 10), fill=LIGHT, width=2)
        size = min(col, row) - 8
        for d in range(days):
            cx, cy = left + name_w + d * col + col / 2, y + row / 2
            draw.rectangle(
                (cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2), outline=INK, width=2
            )


def _dots(draw: ImageDraw.ImageDraw, top: int, step: int = 60) -> None:
    y = top + step / 2
    while y < PAGE_H - MARGIN:
        x = MARGIN + step / 2
        while x < PAGE_W - MARGIN:
            draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=LIGHT)
            x += step
        y += step


def _journal(draw: ImageDraw.ImageDraw, top: int, prompt: str) -> None:
    font = _font(40, "serif")
    lines = _wrap(draw, prompt.strip() or "Escreva sobre o seu dia.", font, PAGE_W - 2 * MARGIN)
    y = top
    for line in lines[:4]:
        draw.text((MARGIN, y), line, fill=INK, font=font)
        y += 56
    _lines(draw, y + 20, PAGE_H - MARGIN)


def render_planner_page(
    *,
    title: str,
    subtitle: str,
    template: str,
    year: int = 2027,
    month: int = 1,
    prompt: str = "",
) -> bytes:
    """Renders one planner/journal page for ``template`` (see ``PLANNER_TEMPLATES``)."""
    if template == "monthly":
        subtitle = subtitle or f"{MONTHS_PT[(month - 1) % 12]} de {year}"
    img, draw, top = _page(title, subtitle)
    if template == "monthly":
        _monthly(draw, top, year, month)
    elif template == "weekly":
        _weekly(draw, top)
    elif template == "daily":
        _daily(draw, top)
    elif template == "habit_tracker":
        _habits(draw, top)
    elif template == "dot_grid":
        _dots(draw, top)
    elif template == "journal":
        _journal(draw, top, prompt)
    else:
        _lines(draw, top, PAGE_H - MARGIN)
    return _png(img)


# -- papercraft ----------------------------------------------------------------------
Point = tuple[float, float]


def _dashed(draw: ImageDraw.ImageDraw, a: Point, b: Point, dash: int = 18) -> None:
    length = math.dist(a, b)
    steps = max(1, int(length // dash))
    for i in range(0, steps, 2):
        t0, t1 = i / steps, min(1.0, (i + 1) / steps)
        draw.line(
            (
                a[0] + (b[0] - a[0]) * t0,
                a[1] + (b[1] - a[1]) * t0,
                a[0] + (b[0] - a[0]) * t1,
                a[1] + (b[1] - a[1]) * t1,
            ),
            fill=INK,
            width=3,
        )


def _tab(draw: ImageDraw.ImageDraw, a: Point, b: Point, depth: float) -> None:
    """Glue tab on the outer side of edge a→b (outer = left of the direction a→b)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = dy / length, -dx / length
    inset = min(depth, length * 0.25)
    p1 = (a[0] + dx / length * inset + nx * depth, a[1] + dy / length * inset + ny * depth)
    p2 = (b[0] - dx / length * inset + nx * depth, b[1] - dy / length * inset + ny * depth)
    draw.polygon([a, p1, p2, b], fill=(240, 240, 240))
    draw.line([a, p1, p2, b], fill=INK, width=4)
    _dashed(draw, a, b)


def _face_label(
    draw: ImageDraw.ImageDraw, box: tuple[float, float, float, float], text: str
) -> None:
    if not text:
        return
    x0, y0, x1, y1 = box
    font = _font(max(18, int((x1 - x0) * 0.09)), "sans")
    lines = _wrap(draw, text, font, int((x1 - x0) * 0.8))[:3]
    for i, line in enumerate(lines):
        draw.text(
            ((x0 + x1) / 2, (y0 + y1) / 2 + (i - len(lines) / 2) * 34),
            line,
            fill=MUTED,
            font=font,
            anchor="mt",
        )


def _rect_net(
    draw: ImageDraw.ImageDraw, top: int, w: float, d: float, h: float, label: str
) -> None:
    """Cross-shaped net of a w x d x h box: a row of four side faces plus top and bottom."""
    total_w = 2 * w + 2 * d
    total_h = 2 * d + h
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    s = min(avail_w / total_w, avail_h / total_h)
    W, D, H = w * s, d * s, h * s
    ox = (PAGE_W - (2 * W + 2 * D)) / 2
    oy = top + 80 + (avail_h - (2 * D + H)) / 2
    row_y0, row_y1 = oy + D, oy + D + H
    xs = [ox, ox + W, ox + W + D, ox + 2 * W + D, ox + 2 * W + 2 * D]
    # outline of side row
    for i in range(4):
        _face_label(draw, (xs[i], row_y0, xs[i + 1], row_y1), label if i == 0 else "")
    draw.line([(xs[0], row_y0), (xs[0], row_y1)], fill=INK, width=4)
    for x in xs[1:4]:
        _dashed(draw, (x, row_y0), (x, row_y1))
    # top and bottom faces attached to the first face
    draw.rectangle((xs[0], oy, xs[1], row_y0), outline=INK, width=4)
    draw.rectangle((xs[0], row_y1, xs[1], row_y1 + D), outline=INK, width=4)
    _dashed(draw, (xs[0], row_y0), (xs[1], row_y0))
    _dashed(draw, (xs[0], row_y1), (xs[1], row_y1))
    # outer cut edges of the side row (excluding where top/bottom attach)
    draw.line([(xs[1], row_y0), (xs[4], row_y0)], fill=INK, width=4)
    draw.line([(xs[1], row_y1), (xs[4], row_y1)], fill=INK, width=4)
    tab = min(W, D, H) * 0.22
    # glue tab on the last side edge, and on the free edges of the other faces
    _tab(draw, (xs[4], row_y0), (xs[4], row_y1), tab)
    for i in (1, 2, 3):
        _tab(draw, (xs[i], row_y0), (xs[i + 1], row_y0), tab)
    _tab(draw, (xs[3], row_y1), (xs[2], row_y1), tab)


def _pyramid_net(draw: ImageDraw.ImageDraw, top: int, label: str) -> None:
    avail = min(PAGE_W - 2 * MARGIN, PAGE_H - top - MARGIN) - 120
    base = avail / 2.6
    slant = base * 0.8
    cx = PAGE_W / 2
    cy = top + 60 + (PAGE_H - top - MARGIN) / 2
    half = base / 2
    sq = [
        (cx - half, cy - half),
        (cx + half, cy - half),
        (cx + half, cy + half),
        (cx - half, cy + half),
    ]
    _face_label(draw, (sq[0][0], sq[0][1], sq[2][0], sq[2][1]), label)
    for i in range(4):
        a, b = sq[i], sq[(i + 1) % 4]
        _dashed(draw, a, b)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        vx, vy = mx - cx, my - cy
        norm = math.hypot(vx, vy) or 1.0
        apex = (mx + vx / norm * slant, my + vy / norm * slant)
        draw.line([a, apex], fill=INK, width=4)
        if i % 2 == 0:
            _tab(draw, apex, b, slant * 0.18)
        else:
            draw.line([apex, b], fill=INK, width=4)


def render_papercraft_page(*, title: str, subtitle: str, model: str, label: str = "") -> bytes:
    """Renders a printable cut-and-fold template for ``model`` (see ``PAPERCRAFT_MODELS``)."""
    img, draw, top = _page(title, subtitle)
    legend = _font(24, "sans")
    draw.text(
        (MARGIN, PAGE_H - MARGIN + 30),
        "Linha contínua: recortar · Linha tracejada: dobrar · Aba cinza: colar",
        fill=MUTED,
        font=legend,
    )
    if model == "pyramid":
        _pyramid_net(draw, top, label)
    elif model == "box":
        _rect_net(draw, top, 1.4, 0.8, 1.0, label)
    else:
        _rect_net(draw, top, 1.0, 1.0, 1.0, label)
    return _png(img)


def planner_template_for(templates: Sequence[str], index: int) -> str:
    valid = [t for t in templates if t in PLANNER_TEMPLATES] or list(PLANNER_TEMPLATES)
    return valid[(index - 1) % len(valid)]


def papercraft_model_for(models: Sequence[str], index: int) -> str:
    valid = [m for m in models if m in PAPERCRAFT_MODELS] or list(PAPERCRAFT_MODELS)
    return valid[(index - 1) % len(valid)]
