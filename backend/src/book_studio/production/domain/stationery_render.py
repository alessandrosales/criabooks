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
PAPERCRAFT_MODELS = (
    "cube",
    "box",
    "pyramid",
    "tetrahedron",
    "triangular_prism",
    "pentagonal_prism",
    "hexagonal_prism",
    "octahedron",
    "house",
    "tall_tower",
    "flat_tray",
    "cylinder",
    "cone",
    "trapezoid_prism",
    "hex_pyramid",
    "bipyramid",
)

# 2-part assemblies: two pages that cut and glue together to form ONE combined 3D object.
PAPERCRAFT_ASSEMBLIES: tuple[tuple[str, str, str, str], ...] = (
    ("rocket_body", "Foguete (Parte 1/2: Corpo)", "rocket_nose", "Foguete (Parte 2/2: Cone)"),
    ("castle_base", "Castelo (Parte 1/2: Muralha)", "castle_tower", "Castelo (Parte 2/2: Torre)"),
    ("robot_body", "Robô (Parte 1/2: Tronco)", "robot_head", "Robô (Parte 2/2: Cabeça)"),
    (
        "lighthouse_tower",
        "Farol (Parte 1/2: Torre)",
        "lighthouse_lantern",
        "Farol (Parte 2/2: Cúpula)",
    ),
    ("truck_cab", "Caminhão (Parte 1/2: Cabine)", "truck_bed", "Caminhão (Parte 2/2: Caçamba)"),
    (
        "lantern_body",
        "Lanterna (Parte 1/2: Corpo)",
        "lantern_roof",
        "Lanterna (Parte 2/2: Cobertura)",
    ),
)

PAPERCRAFT_LABELS: dict[str, str] = {
    "cube": "Cubo",
    "box": "Caixa",
    "pyramid": "Pirâmide",
    "tetrahedron": "Tetraedro",
    "triangular_prism": "Prisma triangular",
    "pentagonal_prism": "Prisma pentagonal",
    "hexagonal_prism": "Prisma hexagonal",
    "octahedron": "Octaedro",
    "house": "Casinha",
    "tall_tower": "Torre",
    "flat_tray": "Estojo",
    "cylinder": "Cilindro",
    "cone": "Cone",
    "trapezoid_prism": "Baú trapezoidal",
    "hex_pyramid": "Pirâmide hexagonal",
    "bipyramid": "Cristal",
    **{
        part_id: title
        for a, at, b, bt in PAPERCRAFT_ASSEMBLIES
        for part_id, title in ((a, at), (b, bt))
    },
}

_ASSEMBLY_NOTES: dict[str, str] = {
    part_id: note
    for a, at, b, bt in PAPERCRAFT_ASSEMBLIES
    for part_id, note in (
        (a, f"Montagem em 2 partes ({at}): cole com a Parte 2/2 para formar o modelo completo."),
        (b, f"Montagem em 2 partes ({bt}): encaixe e cole na Parte 1/2 para finalizar o modelo."),
    )
}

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


def _regular_polygon(
    cx: float, cy: float, radius: float, sides: int, start_angle: float = -math.pi / 2
) -> list[Point]:
    return [
        (
            cx + radius * math.cos(start_angle + 2 * math.pi * i / sides),
            cy + radius * math.sin(start_angle + 2 * math.pi * i / sides),
        )
        for i in range(sides)
    ]


def _poly_pyramid_net(draw: ImageDraw.ImageDraw, top: int, sides: int, label: str) -> None:
    """N-sided pyramid net: central regular N-gon base with N triangular faces radiating out."""
    avail = min(PAGE_W - 2 * MARGIN, PAGE_H - top - MARGIN) - 140
    cx = PAGE_W / 2
    cy = top + 60 + (PAGE_H - top - MARGIN) / 2
    radius = avail / 4.2
    slant = radius * (1.25 if sides <= 4 else 1.15)
    base = _regular_polygon(cx, cy, radius, sides)
    _face_label(
        draw,
        (cx - radius * 0.65, cy - radius * 0.65, cx + radius * 0.65, cy + radius * 0.65),
        label,
    )
    for i in range(sides):
        a, b = base[i], base[(i + 1) % sides]
        _dashed(draw, a, b)
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        vx, vy = mx - cx, my - cy
        norm = math.hypot(vx, vy) or 1.0
        apex = (mx + vx / norm * slant, my + vy / norm * slant)
        draw.line([a, apex], fill=INK, width=4)
        if i % 2 == 0:
            _tab(draw, apex, b, slant * 0.16)
        else:
            draw.line([apex, b], fill=INK, width=4)


def _prism_net(
    draw: ImageDraw.ImageDraw, top: int, sides: int, height_ratio: float, label: str
) -> None:
    """N-sided regular prism net: row of N side rectangles + two regular N-gon caps."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    # Circumradius R of regular N-gon with side s: R = s / (2 sin(pi/N)), apothem = s / (2 tan(pi/N))
    cap_h_ratio = (1.0 / math.sin(math.pi / sides)) if sides > 2 else 1.0
    total_w_ratio = float(sides)
    total_h_ratio = height_ratio + 2 * cap_h_ratio
    side = min(avail_w / total_w_ratio, avail_h / total_h_ratio)
    h = side * height_ratio
    cap_h = side * cap_h_ratio
    ox = (PAGE_W - sides * side) / 2
    oy = top + 70 + (avail_h - (h + 2 * cap_h)) / 2
    row_y0, row_y1 = oy + cap_h, oy + cap_h + h
    xs = [ox + i * side for i in range(sides + 1)]
    _face_label(draw, (xs[0], row_y0, xs[1], row_y1), label)
    draw.line([(xs[0], row_y0), (xs[0], row_y1)], fill=INK, width=4)
    for x in xs[1:sides]:
        _dashed(draw, (x, row_y0), (x, row_y1))
    # Top and bottom regular polygons attached to edge 0 (xs[0]..xs[1])
    apothem = side / (2 * math.tan(math.pi / sides))
    radius = side / (2 * math.sin(math.pi / sides))
    top_cx, top_cy = (xs[0] + xs[1]) / 2, row_y0 - apothem
    bot_cx, bot_cy = (xs[0] + xs[1]) / 2, row_y1 + apothem
    # Align polygon edge with horizontal attachment segment
    top_angle = math.pi / 2 + math.pi / sides
    bot_angle = -math.pi / 2 + math.pi / sides
    top_poly = _regular_polygon(top_cx, top_cy, radius, sides, start_angle=top_angle)
    bot_poly = _regular_polygon(bot_cx, bot_cy, radius, sides, start_angle=bot_angle)
    draw.polygon(top_poly, outline=INK, width=4)
    draw.polygon(bot_poly, outline=INK, width=4)
    _dashed(draw, (xs[0], row_y0), (xs[1], row_y0))
    _dashed(draw, (xs[0], row_y1), (xs[1], row_y1))
    draw.line([(xs[1], row_y0), (xs[sides], row_y0)], fill=INK, width=4)
    draw.line([(xs[1], row_y1), (xs[sides], row_y1)], fill=INK, width=4)
    tab = min(side, h) * 0.22
    _tab(draw, (xs[sides], row_y0), (xs[sides], row_y1), tab)
    for i in range(1, sides):
        _tab(draw, (xs[i], row_y0), (xs[i + 1], row_y0), tab)
        if i % 2 == 1:
            _tab(draw, (xs[i + 1], row_y1), (xs[i], row_y1), tab)


def _octahedron_net(
    draw: ImageDraw.ImageDraw, top: int, label: str, elongated: bool = False
) -> None:
    """8-triangle strip net (octahedron or elongated crystal bipyramid)."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    h_mult = 1.25 if elongated else (math.sqrt(3) / 2)
    # Strip of 4 up-down pairs across width ~4.5*s, height ~2*h
    s = min(avail_w / 4.6, avail_h / (2.4 * h_mult))
    h = s * h_mult
    ox = (PAGE_W - 4.5 * s) / 2
    cy = top + 70 + avail_h / 2
    y_mid = cy
    y_top = cy - h
    y_bot = cy + h
    tab = s * 0.16

    # 4 alternating triangles along the center strip + 2 top + 2 bottom
    top_pts = [(ox + (i + 0.5) * s, y_top) for i in range(4)]
    mid_pts = [(ox + i * s, y_mid) for i in range(5)]
    bot_pts = [(ox + (i + 0.5) * s, y_bot) for i in range(4)]

    # Draw 6 triangles in the main strip + 2 caps (8 triangles total)
    tris: list[tuple[Point, Point, Point]] = [
        (mid_pts[0], top_pts[0], mid_pts[1]),
        (mid_pts[1], top_pts[0], top_pts[1]),
        (mid_pts[1], top_pts[1], mid_pts[2]),
        (mid_pts[2], top_pts[1], top_pts[2]),
        (mid_pts[2], top_pts[2], mid_pts[3]),
        (mid_pts[3], top_pts[2], top_pts[3]),
        (mid_pts[1], mid_pts[2], bot_pts[1]),
        (mid_pts[2], mid_pts[3], bot_pts[2]),
    ]
    for a, b, c in tris:
        draw.polygon([a, b, c], outline=INK, width=4)
    # Mark interior shared edges as dashed folds
    folds = [
        (mid_pts[1], top_pts[0]),
        (mid_pts[1], top_pts[1]),
        (mid_pts[2], top_pts[1]),
        (mid_pts[2], top_pts[2]),
        (mid_pts[3], top_pts[2]),
        (mid_pts[1], mid_pts[2]),
        (mid_pts[2], mid_pts[3]),
    ]
    for a, b in folds:
        _dashed(draw, a, b)
    # Glue tabs on selected outer edges
    _tab(draw, mid_pts[0], top_pts[0], tab)
    _tab(draw, top_pts[0], top_pts[1], tab)
    _tab(draw, top_pts[2], top_pts[3], tab)
    _tab(draw, mid_pts[3], bot_pts[2], tab)
    _tab(draw, bot_pts[1], mid_pts[1], tab)
    _face_label(draw, (mid_pts[1][0], y_top + h * 0.25, mid_pts[2][0], y_mid), label)


def _house_net(draw: ImageDraw.ImageDraw, top: int, label: str) -> None:
    """House net: 4 walls + pitched gable triangles + 2 roof slopes + square floor."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    s = min(avail_w / 4.4, avail_h / 3.4)
    roof_h = s * 0.72
    ox = (PAGE_W - 4 * s) / 2
    oy = top + 70 + (avail_h - (s * 2 + roof_h)) / 2
    y0, y1 = oy + roof_h, oy + roof_h + s
    xs = [ox + i * s for i in range(5)]
    _face_label(draw, (xs[0], y0, xs[1], y1), label)
    # Wall strip
    draw.line([(xs[0], y0), (xs[0], y1)], fill=INK, width=4)
    for x in xs[1:4]:
        _dashed(draw, (x, y0), (x, y1))
    draw.line([(xs[0], y1), (xs[4], y1)], fill=INK, width=4)
    # Floor attached below wall 0
    draw.rectangle((xs[0], y1, xs[1], y1 + s), outline=INK, width=4)
    _dashed(draw, (xs[0], y1), (xs[1], y1))
    # Gables on walls 0 and 2; rectangular roof panels on walls 1 and 3
    for i in (0, 2):
        apex = ((xs[i] + xs[i + 1]) / 2, oy)
        draw.line([(xs[i], y0), apex, (xs[i + 1], y0)], fill=INK, width=4)
        _dashed(draw, (xs[i], y0), (xs[i + 1], y0))
        _tab(draw, apex, (xs[i + 1], y0), s * 0.16)
    for i in (1, 3):
        draw.rectangle((xs[i], oy, xs[i + 1], y0), outline=INK, width=4)
        _dashed(draw, (xs[i], y0), (xs[i + 1], y0))
    _tab(draw, (xs[4], y0), (xs[4], y1), s * 0.2)
    _tab(draw, (xs[3], y1), (xs[2], y1), s * 0.2)


def _cylinder_net(draw: ImageDraw.ImageDraw, top: int, label: str, tall: bool = False) -> None:
    """Cylinder net: rectangular body + two circular end caps + glue tab."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    body_h_ratio = 2.0 if tall else 1.25
    # circumference = 2*pi*r, cap diameter = 2*r
    r = min(avail_w / (2 * math.pi + 0.6), avail_h / (body_h_ratio * 2 + 4.2))
    circ = 2 * math.pi * r
    body_h = body_h_ratio * 2 * r
    ox = (PAGE_W - circ) / 2
    oy = top + 70 + (avail_h - (body_h + 4 * r)) / 2
    y0, y1 = oy + 2 * r, oy + 2 * r + body_h
    draw.rectangle((ox, y0, ox + circ, y1), outline=INK, width=4)
    _face_label(draw, (ox, y0, ox + circ, y1), label)
    # Circular caps attached tangent to top and bottom
    cap_x = ox + circ * 0.3
    draw.ellipse((cap_x - r, y0 - 2 * r, cap_x + r, y0), outline=INK, width=4)
    draw.ellipse((cap_x - r, y1, cap_x + r, y1 + 2 * r), outline=INK, width=4)
    _tab(draw, (ox + circ, y0), (ox + circ, y1), r * 0.32)
    # Small sawtooth tabs along top and bottom body edges
    teeth = 8
    step = circ / teeth
    for i in range(teeth):
        tx0, tx1 = ox + i * step, ox + (i + 1) * step
        if abs((tx0 + tx1) / 2 - cap_x) > r * 0.45:
            _tab(draw, (tx0, y0), (tx1, y0), r * 0.22)
            _tab(draw, (tx1, y1), (tx0, y1), r * 0.22)


def _cone_net(draw: ImageDraw.ImageDraw, top: int, label: str) -> None:
    """Cone net: circular sector with glue tab + circular base."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    slant = min(avail_w * 0.46, avail_h * 0.48)
    base_r = slant * 0.38
    cx = PAGE_W / 2
    cy = top + 120 + slant * 0.88
    # 140-degree sector pointing upward
    a0, a1 = -160.0, -20.0
    rad0, rad1 = math.radians(a0), math.radians(a1)
    p0 = (cx + slant * math.cos(rad0), cy + slant * math.sin(rad0))
    p1 = (cx + slant * math.cos(rad1), cy + slant * math.sin(rad1))
    draw.arc((cx - slant, cy - slant, cx + slant, cy + slant), start=a0, end=a1, fill=INK, width=4)
    draw.line([(cx, cy), p0], fill=INK, width=4)
    _tab(draw, p1, (cx, cy), slant * 0.1)
    _face_label(
        draw, (cx - slant * 0.45, cy - slant * 0.72, cx + slant * 0.45, cy - slant * 0.2), label
    )
    # Base circle below apex
    by = min(PAGE_H - MARGIN - base_r - 30, cy + base_r + 40)
    draw.ellipse((cx - base_r, by - base_r, cx + base_r, by + base_r), outline=INK, width=4)


def _trapezoid_prism_net(draw: ImageDraw.ImageDraw, top: int, label: str) -> None:
    """Trapezoidal prism (chest/hull) net: 4 rectangular faces + 2 trapezoid end caps."""
    avail_w = PAGE_W - 2 * MARGIN - 160
    avail_h = PAGE_H - top - MARGIN - 160
    # Side widths: bottom(1.4), slant(0.85), top(0.8), slant(0.85)
    widths = [1.4, 0.85, 0.8, 0.85]
    length = 1.35
    trap_h = 0.78
    s = min(avail_w / sum(widths), avail_h / (length + 2 * trap_h))
    ws = [w * s for w in widths]
    H = length * s
    TH = trap_h * s
    ox = (PAGE_W - sum(ws)) / 2
    oy = top + 70 + (avail_h - (H + 2 * TH)) / 2
    y0, y1 = oy + TH, oy + TH + H
    xs = [ox]
    for w in ws:
        xs.append(xs[-1] + w)
    _face_label(draw, (xs[0], y0, xs[1], y1), label)
    draw.line([(xs[0], y0), (xs[0], y1)], fill=INK, width=4)
    for x in xs[1:4]:
        _dashed(draw, (x, y0), (x, y1))
    draw.line([(xs[1], y0), (xs[4], y0)], fill=INK, width=4)
    draw.line([(xs[1], y1), (xs[4], y1)], fill=INK, width=4)
    inset = (ws[0] - ws[2]) / 2
    top_trap = [(xs[0], y0), (xs[0] + inset, oy), (xs[1] - inset, oy), (xs[1], y0)]
    bot_trap = [(xs[0], y1), (xs[1], y1), (xs[1] - inset, y1 + TH), (xs[0] + inset, y1 + TH)]
    draw.polygon(top_trap, outline=INK, width=4)
    draw.polygon(bot_trap, outline=INK, width=4)
    _dashed(draw, (xs[0], y0), (xs[1], y0))
    _dashed(draw, (xs[0], y1), (xs[1], y1))
    tab = min(ws) * 0.22
    _tab(draw, (xs[4], y0), (xs[4], y1), tab)
    for i in (1, 2, 3):
        _tab(draw, (xs[i], y0), (xs[i + 1], y0), tab)
    _tab(draw, (xs[3], y1), (xs[2], y1), tab)


def render_papercraft_page(
    *,
    title: str,
    subtitle: str,
    model: str,
    label: str = "",
    variant: int = 0,
    assembly_note: str = "",
) -> bytes:
    """Renders a printable cut-and-fold template for ``model`` (see ``PAPERCRAFT_MODELS``)."""
    img, draw, top = _page(title, subtitle)
    legend = _font(24, "sans")
    note = assembly_note or _ASSEMBLY_NOTES.get(model, "")
    if note:
        draw.text((MARGIN, PAGE_H - MARGIN - 10), note, fill=INK, font=legend)
    draw.text(
        (MARGIN, PAGE_H - MARGIN + 30),
        "Linha contínua: recortar · Linha tracejada: dobrar · Aba cinza: colar",
        fill=MUTED,
        font=legend,
    )
    if model == "pyramid":
        _pyramid_net(draw, top, label)
    elif model == "tetrahedron":
        _poly_pyramid_net(draw, top, 3, label)
    elif model == "hex_pyramid" or model == "lantern_roof":
        _poly_pyramid_net(draw, top, 6, label)
    elif model == "triangular_prism":
        _prism_net(draw, top, 3, 1.45, label)
    elif model == "pentagonal_prism":
        _prism_net(draw, top, 5, 1.35, label)
    elif model == "hexagonal_prism" or model == "lantern_body":
        _prism_net(draw, top, 6, 1.4, label)
    elif model == "octahedron":
        _octahedron_net(draw, top, label, elongated=False)
    elif model == "bipyramid":
        _octahedron_net(draw, top, label, elongated=True)
    elif model == "house" or model == "castle_tower":
        _house_net(draw, top, label)
    elif model == "tall_tower":
        _rect_net(draw, top, 0.72, 0.72, 1.85, label)
    elif model == "flat_tray":
        _rect_net(draw, top, 1.65, 1.15, 0.46, label)
    elif model == "cylinder" or model == "rocket_body":
        _cylinder_net(draw, top, label, tall=(model == "rocket_body"))
    elif model == "lighthouse_tower":
        _cylinder_net(draw, top, label, tall=True)
    elif model == "cone" or model == "rocket_nose" or model == "lighthouse_lantern":
        _cone_net(draw, top, label)
    elif model == "trapezoid_prism" or model == "truck_bed":
        _trapezoid_prism_net(draw, top, label)
    elif model == "castle_base":
        _rect_net(draw, top, 1.8, 1.1, 0.7, label)
    elif model == "robot_body":
        _rect_net(draw, top, 1.1, 0.75, 1.45, label)
    elif model == "robot_head":
        _rect_net(draw, top, 0.95, 0.95, 0.82, label)
    elif model == "truck_cab":
        _rect_net(draw, top, 1.0, 0.9, 1.15, label)
    elif model == "box":
        _rect_net(draw, top, 1.4, 0.8, 1.0, label)
    elif model.startswith("custom_prism_"):
        # Unique parametric variation for very large books (29+ pages)
        sides = 3 + (variant % 5)
        h_ratio = 0.85 + ((variant // 5) % 6) * 0.22
        _prism_net(draw, top, sides, h_ratio, label)
    else:
        _rect_net(draw, top, 1.0, 1.0, 1.0, label)
    return _png(img)


def planner_template_for(templates: Sequence[str], index: int) -> str:
    valid = [t for t in templates if t in PLANNER_TEMPLATES] or list(PLANNER_TEMPLATES)
    return valid[(index - 1) % len(valid)]


def papercraft_model_for(models: Sequence[str], index: int) -> str:
    """Returns a non-repeating papercraft model for 1-based ``index``.

    Prioritizes the author's selected base models without repetition, then uses the
    remaining distinct 3D shapes, then paired 2-part assemblies (where two pages glue
    together into one combined object), and finally unique parametric prisms.
    """
    preferred = [m for m in models if m in PAPERCRAFT_MODELS]
    singles: list[str] = list(dict.fromkeys([*preferred, *PAPERCRAFT_MODELS]))
    pos = max(0, index - 1)
    if pos < len(singles):
        return singles[pos]
    assembly_parts = [part for a, _at, b, _bt in PAPERCRAFT_ASSEMBLIES for part in (a, b)]
    rem = pos - len(singles)
    if rem < len(assembly_parts):
        return assembly_parts[rem]
    return f"custom_prism_{rem - len(assembly_parts) + 1}"
