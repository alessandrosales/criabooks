"""Front-matter pages (title, "belongs to", color test) rasterised for the EPUB.

The PDF draws these with ReportLab; an EPUB has no print engine, so the same pages are
drawn with Pillow at the size of the illustrations. Fonts use Pillow's bundled scalable
face, so no system font is needed.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from pathlib import Path

import reportlab
from PIL import Image, ImageDraw, ImageFont

_INK = (0, 0, 0)
_Font = ImageFont.FreeTypeFont | ImageFont.ImageFont


def _font(size: float, bold: bool = False) -> _Font:
    """Vera ships with ReportLab and covers accented Latin letters (Pillow's default does not)."""
    name = "VeraBd.ttf" if bold else "Vera.ttf"
    try:
        return ImageFont.truetype(
            str(Path(reportlab.__file__).parent / "fonts" / name), max(8, round(size))
        )
    except OSError:
        return ImageFont.load_default(max(8, round(size)))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: _Font, max_w: float) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _center(
    draw: ImageDraw.ImageDraw, w: int, y: float, text: str, font: _Font, bold: int = 0
) -> None:
    draw.text(
        (w / 2, y), text, font=font, fill=_INK, anchor="mm", stroke_width=bold, stroke_fill=_INK
    )


def _canvas(size: tuple[int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw, float]:
    img = Image.new("RGB", size, "white")
    return img, ImageDraw.Draw(img), size[0] / 612  # 612 pt = 8.5 in, the unit the PDF layout uses


def _png(img: Image.Image) -> bytes:
    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def title_page(size: tuple[int, int], title: str, synopsis: str = "", author: str = "") -> bytes:
    img, d, k = _canvas(size)
    w, h = size
    inset = 0.65 * 72 * k
    d.rounded_rectangle(
        (inset, inset, w - inset, h - inset),
        radius=18 * k,
        outline=_INK,
        width=max(2, round(1.5 * k)),
    )
    max_w = w - 2 * inset - 0.9 * 72 * k
    fsize = 28 * k
    font = _font(fsize, True)
    lines = _wrap(d, title, font, max_w)
    while len(lines) > 3 and fsize > 18 * k:
        fsize -= 2 * k
        font = _font(fsize, True)
        lines = _wrap(d, title, font, max_w)
    line_h = fsize * 1.28
    y = h * 0.40 - ((len(lines) - 1) * line_h) / 2
    for line in lines:
        _center(d, w, y, line, font)
        y += line_h
    text_bottom = y + 6 * k
    author_y = h * 0.81
    if synopsis.strip():
        sfont = _font(11 * k)
        lines = _wrap(d, synopsis.strip(), sfont, w - 2 * inset - 1.2 * 72 * k)
        sy = text_bottom + 26 * k
        step = 14 * k
        room = max(1, int((author_y - 26 * k - sy) // step))
        if len(lines) > room:
            lines = lines[:room]
            lines[-1] = lines[-1].rstrip(".") + "…"
        for line in lines:
            _center(d, w, sy, line, sfont)
            sy += step
    if author:
        _center(d, w, author_y, author, _font(13 * k))
    return _png(img)


def belongs_to_page(size: tuple[int, int], language: str = "en") -> bytes:
    img, d, k = _canvas(size)
    w, h = size
    pt = language.lower().startswith("pt")
    heading = "Este livro pertence a" if pt else "This book belongs to"
    footer = (
        "Pegue seus lápis ou marcadores e divirta-se!"
        if pt
        else "Grab your pencils or markers and enjoy!"
    )
    bw, bh = w * 0.68, h * 0.34
    x0, y0 = (w - bw) / 2, (h - bh) / 2
    d.rounded_rectangle(
        (x0, y0, x0 + bw, y0 + bh), radius=22 * k, outline=_INK, width=max(2, round(2.2 * k))
    )
    d.rounded_rectangle(
        (x0 + 10 * k, y0 + 10 * k, x0 + bw - 10 * k, y0 + bh - 10 * k),
        radius=16 * k,
        outline=_INK,
        width=max(1, round(k)),
    )
    _center(d, w, y0 + bh * 0.28, heading, _font(20 * k, True))
    margin = bw * 0.12
    line_y = y0 + bh * 0.58
    x = x0 + margin
    while x < x0 + bw - margin:  # dashed line
        d.line(
            (x, line_y, min(x + 3 * k * 2, x0 + bw - margin), line_y),
            fill=_INK,
            width=max(1, round(1.2 * k)),
        )
        x += 3 * k * 2.2
    _center(d, w, y0 + bh * 0.80, footer, _font(11 * k))
    return _png(img)


def color_test_page(size: tuple[int, int], language: str = "en") -> bytes:
    img, d, k = _canvas(size)
    w, h = size
    pt = language.lower().startswith("pt")
    heading = "Página de Teste de Cores" if pt else "Color Test Page"
    sub = (
        "Teste seus marcadores e lápis aqui antes de começar a colorir."
        if pt
        else "Test your markers and pencils here before coloring."
    )
    _center(d, w, 1.15 * 72 * k, heading, _font(22 * k, True))
    _center(d, w, 1.48 * 72 * k, sub, _font(11 * k))
    cols, rows = 4, 5
    mx, top, bottom, gap = 0.9 * 72 * k, 2.0 * 72 * k, h - 0.95 * 72 * k, 0.22 * 72 * k
    cw = (w - 2 * mx - (cols - 1) * gap) / cols
    ch = (bottom - top - (rows - 1) * gap) / rows
    for r in range(rows):
        for c in range(cols):
            x, y = mx + c * (cw + gap), top + r * (ch + gap)
            d.rounded_rectangle(
                (x, y, x + cw, y + ch), radius=10 * k, outline=_INK, width=max(1, round(1.4 * k))
            )
            d.line(
                (x + 8 * k, y + ch * 0.74, x + cw - 8 * k, y + ch * 0.74),
                fill=_INK,
                width=max(1, round(k)),
            )
    return _png(img)


def front_matter(
    size: tuple[int, int],
    *,
    title: str,
    author: str,
    synopsis: str,
    language: str,
    include_title: bool,
    include_belongs_to: bool,
    include_color_test: bool,
) -> Sequence[bytes]:
    pages: list[bytes] = []
    if include_title:
        pages.append(title_page(size, title, synopsis, author))
    if include_belongs_to:
        pages.append(belongs_to_page(size, language))
    if include_color_test:
        pages.append(color_test_page(size, language))
    return pages
