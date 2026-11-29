"""Layouts of the copyright, welcome, thank-you, "more books" and about pages.

Each layout is written once against a small ``Surface`` (points, top-left origin) and drawn
either on a ReportLab canvas (vector text with embedded fonts, for print) or on a Pillow
image (for the fixed-layout EPUB). Text stays inside a 1 in side margin, clear of the
widest KDP gutter, and no frame runs into the margins.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Literal, Protocol

from PIL import Image, ImageDraw, ImageFont
from reportlab.graphics.barcode import qrencoder
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from book_studio.production.domain import fonts
from book_studio.production.domain.matter import BookMatter, CopyrightInfo, TextPage, text

Align = Literal["center", "left", "right"]
_INCH = 72.0
_MIN_SIZE = 7.5  # KDP's minimum is 7 pt


class Surface(Protocol):
    width: float
    height: float
    language: str

    def text_width(self, value: str, size: float, style: fonts.Style = "regular") -> float: ...

    def text(
        self,
        x: float,
        y: float,
        value: str,
        size: float,
        style: fonts.Style = "regular",
        align: Align = "center",
    ) -> None: ...

    def qr(self, x: float, y: float, size: float, url: str) -> None: ...

    def image(self, path: Path, x: float, y: float, w: float, h: float) -> None: ...


# -- surfaces ------------------------------------------------------------------------
class PdfSurface:
    """Draws on the current ReportLab page; ``y`` is measured from the top."""

    def __init__(self, c: canvas.Canvas, width: float, height: float, language: str) -> None:
        self.c, self.width, self.height, self.language = c, width, height, language

    def _font(self, style: fonts.Style) -> str:
        return fonts.pdf_font(self.language, "sans", style)

    def text_width(self, value: str, size: float, style: fonts.Style = "regular") -> float:
        return float(pdfmetrics.stringWidth(value, self._font(style), size))

    def text(
        self,
        x: float,
        y: float,
        value: str,
        size: float,
        style: fonts.Style = "regular",
        align: Align = "center",
    ) -> None:
        self.c.setFillColorRGB(0, 0, 0)
        self.c.setFont(self._font(style), size)
        draw = {
            "center": self.c.drawCentredString,
            "left": self.c.drawString,
            "right": self.c.drawRightString,
        }[align]
        draw(x, self.height - y, value)

    def qr(self, x: float, y: float, size: float, url: str) -> None:
        matrix = qr_matrix(url)
        cell = size / len(matrix)
        self.c.setFillColorRGB(0, 0, 0)
        for r, row in enumerate(matrix):
            for col, dark in enumerate(row):
                if dark:
                    top = self.height - (y + (r + 1) * cell)
                    self.c.rect(x + col * cell, top, cell, cell, stroke=0, fill=1)

    def image(self, path: Path, x: float, y: float, w: float, h: float) -> None:
        self.c.drawImage(ImageReader(str(path)), x, self.height - y - h, w, h, mask="auto")


class ImageSurface:
    """Draws on a Pillow image; ``k`` is pixels per point."""

    def __init__(self, img: Image.Image, k: float, language: str) -> None:
        self.img, self.k, self.language = img, k, language
        self.width, self.height = img.width / k, img.height / k
        self.draw = ImageDraw.Draw(img)
        self._cache: dict[tuple[fonts.Style, int], ImageFont.FreeTypeFont] = {}

    def _font(self, size: float, style: fonts.Style) -> ImageFont.FreeTypeFont:
        px = max(6, round(size * self.k))
        key = (style, px)
        if key not in self._cache:
            path = fonts.font_path(self.language, "sans", style)
            self._cache[key] = ImageFont.truetype(str(path), px)
        return self._cache[key]

    def text_width(self, value: str, size: float, style: fonts.Style = "regular") -> float:
        return float(self.draw.textlength(value, font=self._font(size, style))) / self.k

    def text(
        self,
        x: float,
        y: float,
        value: str,
        size: float,
        style: fonts.Style = "regular",
        align: Align = "center",
    ) -> None:
        anchor = {"center": "ms", "left": "ls", "right": "rs"}[align]
        self.draw.text(
            (x * self.k, y * self.k),
            value,
            font=self._font(size, style),
            fill=(0, 0, 0),
            anchor=anchor,
        )

    def qr(self, x: float, y: float, size: float, url: str) -> None:
        matrix = qr_matrix(url)
        cell = size * self.k / len(matrix)
        x0, y0 = x * self.k, y * self.k
        for r, row in enumerate(matrix):
            for col, dark in enumerate(row):
                if dark:
                    self.draw.rectangle(
                        (
                            round(x0 + col * cell),
                            round(y0 + r * cell),
                            round(x0 + (col + 1) * cell) - 1,
                            round(y0 + (r + 1) * cell) - 1,
                        ),
                        fill=(0, 0, 0),
                    )

    def image(self, path: Path, x: float, y: float, w: float, h: float) -> None:
        with Image.open(path) as source:
            logo = source.convert("RGBA").resize(
                (max(1, round(w * self.k)), max(1, round(h * self.k)))
            )
        self.img.paste(logo, (round(x * self.k), round(y * self.k)), logo)


def qr_matrix(url: str, quiet: int = 4) -> list[list[bool]]:
    """QR modules for ``url`` with the standard quiet zone around them."""
    qr = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
    qr.addData(url)
    qr.make()
    n = qr.getModuleCount()
    blank = [False] * (n + 2 * quiet)
    rows = [list(blank) for _ in range(quiet)]
    for r in range(n):
        rows.append([False] * quiet + [bool(qr.isDark(r, c)) for c in range(n)] + [False] * quiet)
    rows.extend(list(blank) for _ in range(quiet))
    return rows


# -- text helpers ----------------------------------------------------------------------
def _break_long(s: Surface, word: str, size: float, style: fonts.Style, max_w: float) -> list[str]:
    """Splits a word (or a run of CJK text, which has no spaces) by characters."""
    parts: list[str] = []
    current = ""
    for char in word:
        if current and s.text_width(current + char, size, style) > max_w:
            parts.append(current)
            current = char
        else:
            current += char
    if current:
        parts.append(current)
    return parts


def wrap(
    s: Surface, value: str, size: float, max_w: float, style: fonts.Style = "regular"
) -> list[str]:
    """Lines of ``value``; ``\\n`` starts a paragraph, rendered as an empty line between."""
    lines: list[str] = []
    cjk = fonts.needs_cjk(s.language)
    for index, paragraph in enumerate(p.strip() for p in value.split("\n") if p.strip()):
        if index:
            lines.append("")
        if cjk:  # Japanese breaks between any two characters, spaces or not
            lines.extend(_break_long(s, paragraph, size, style, max_w))
            continue
        current = ""
        for word in paragraph.split():
            pieces = (
                _break_long(s, word, size, style, max_w)
                if s.text_width(word, size, style) > max_w
                else [word]
            )
            for piece in pieces:
                trial = f"{current} {piece}".strip()
                if not current or s.text_width(trial, size, style) <= max_w:
                    current = trial
                else:
                    lines.append(current)
                    current = piece
        if current:
            lines.append(current)
    return lines


def _fit(
    s: Surface,
    value: str,
    max_w: float,
    max_h: float,
    size: float,
    style: fonts.Style = "regular",
    leading: float = 1.4,
) -> tuple[float, list[str]]:
    """Largest size (down to the KDP minimum) at which ``value`` fits the box."""
    while True:
        lines = wrap(s, value, size, max_w, style)
        if len(lines) * size * leading <= max_h or size <= _MIN_SIZE:
            return size, lines
        size = max(_MIN_SIZE, size - 0.5)


def _lines(
    s: Surface,
    lines: list[str],
    y: float,
    size: float,
    style: fonts.Style = "regular",
    leading: float = 1.4,
) -> float:
    """Draws centered lines with the first baseline at ``y``; returns the next baseline."""
    for line in lines:
        if line:
            s.text(s.width / 2, y, line, size, style)
        y += size * leading
    return y


def _side(s: Surface) -> float:
    return min(_INCH, s.width * 0.16)


# -- pages ---------------------------------------------------------------------------
def copyright_page(s: Surface, info: CopyrightInfo) -> None:
    """Small type at the foot of the page, as on the verso of a title page."""
    lang = s.language
    max_w = s.width - 2 * _side(s)
    size, leading = 8.5, 1.45
    blocks: list[tuple[list[str], fonts.Style]] = [
        (wrap(s, info.title, 10, max_w, "bold"), "bold"),
        ([""], "regular"),
        (wrap(s, f"© {info.year} {info.holder}. {text(lang, 'rights')}", size, max_w), "regular"),
        ([""], "regular"),
        (wrap(s, text(lang, "notice"), size, max_w), "regular"),
    ]
    if info.personal_use:
        blocks.append((wrap(s, text(lang, "personal_use"), size, max_w), "regular"))
    tail: list[str] = []
    if info.isbn.strip():
        tail.append(f"ISBN {info.isbn.strip()}")
    if info.imprint.strip():
        tail.append(text(lang, "published_by", imprint=info.imprint.strip()))
    tail.append(text(lang, "created_with"))
    blocks.append(([""], "regular"))
    blocks.append(([line for t in tail for line in wrap(s, t, size, max_w)], "regular"))

    total = sum(len(lines) for lines, _ in blocks) * size * leading
    y = s.height - 0.9 * _INCH - total + size
    for lines, style in blocks:
        y = _lines(s, lines, y, 10 if style == "bold" else size, style, leading)


def text_page(s: Surface, page: TextPage) -> None:
    """Welcome page: a heading and a short letter to the reader."""
    max_w = s.width - 2 * _side(s)
    y = s.height * 0.2
    if page.title.strip():
        h_size, h_lines = _fit(s, page.title.strip(), max_w, 3 * 30, 24, "bold", 1.25)
        y = _lines(s, h_lines, y, h_size, "bold", 1.25) + 18
    size, lines = _fit(s, page.text, max_w, s.height - y - 1.1 * _INCH, 14)
    _lines(s, lines, y + size, size)


def thanks_page(s: Surface, page: TextPage, review_url: str) -> None:
    lang = s.language
    max_w = s.width - 2 * _side(s)
    title = page.title.strip() or text(lang, "thanks_title")
    y = s.height * (0.24 if review_url else 0.36)
    h_size, h_lines = _fit(s, title, max_w, 2 * 36, 28, "bold", 1.25)
    y = _lines(s, h_lines, y, h_size, "bold", 1.25) + 10
    body = page.text.strip() or text(lang, "thanks_text")
    size, lines = _fit(s, body, max_w, s.height * 0.18, 15)
    y = _lines(s, lines, y + size, size) + 14
    a_size, a_lines = _fit(s, text(lang, "review_ask"), max_w, s.height * 0.16, 11)
    y = _lines(s, a_lines, y + a_size, a_size) + 8
    if review_url.strip():
        qr = min(1.3 * _INCH, s.height - y - 0.9 * _INCH - 20)
        if qr >= 0.75 * _INCH:  # smaller codes do not scan reliably once printed
            s.qr((s.width - qr) / 2, y, qr, review_url.strip())
            s.text(s.width / 2, y + qr + 12, text(lang, "scan_review"), 9)


def more_books_page(s: Surface, matter: BookMatter) -> None:
    lang = s.language
    max_w = s.width - 2 * _side(s)
    y = s.height * 0.22
    h_size, h_lines = _fit(s, text(lang, "more_heading"), max_w, 2 * 32, 24, "bold", 1.25)
    y = _lines(s, h_lines, y, h_size, "bold", 1.25) + 8
    name = matter.author.strip() or matter.publisher_name
    size, lines = _fit(s, text(lang, "more_by", name=name), max_w, 60, 14)
    y = _lines(s, lines, y + size, size) + 16
    qr = min(1.6 * _INCH, s.height - y - 1.2 * _INCH)
    url = matter.more_books_url.strip()
    if qr >= 0.75 * _INCH:
        s.qr((s.width - qr) / 2, y, qr, url)
        y += qr + 14
        s.text(s.width / 2, y, text(lang, "scan_more"), 10)
        y += 14
    _lines(s, wrap(s, url, 8, max_w), y, 8)


def about_page(s: Surface, matter: BookMatter, logo: Path | None) -> None:
    lang = s.language
    max_w = s.width - 2 * _side(s)
    y = 1.1 * _INCH
    bio = matter.author_bio.strip()
    if bio:
        y = _lines(s, [text(lang, "about_author")], y + 18, 18, "bold") + 4
        size, lines = _fit(s, bio, max_w, s.height * 0.36, 11.5)
        y = _lines(s, lines, y + size, size) + 22
    else:
        y = s.height * 0.3
    y = _lines(s, [text(lang, "about_publisher")], y + 18, 18, "bold") + 6
    if logo is not None and logo.exists():
        with Image.open(logo) as img:
            ratio = img.width / img.height if img.height else 1.0
        h = min(0.9 * _INCH, s.height - y - 1.8 * _INCH)
        if h > 0.3 * _INCH:
            w = min(2.2 * _INCH, h * ratio)
            h = w / ratio
            s.image(logo, (s.width - w) / 2, y, w, h)
            y += h + 14
    size, lines = _fit(
        s,
        text(lang, "publisher_text", imprint=matter.publisher_name),
        max_w,
        s.height - y - _INCH,
        11,
    )
    _lines(s, lines, y + size, size)


MATTER_KINDS = frozenset({"copyright", "welcome", "thanks", "more_books", "about"})


def draw_matter_page(s: Surface, kind: str, matter: BookMatter, logo: Path | None) -> None:
    pages: dict[str, Callable[[], None]] = {
        "copyright": lambda: copyright_page(s, matter.copyright) if matter.copyright else None,
        "welcome": lambda: text_page(s, matter.welcome) if matter.welcome else None,
        "thanks": lambda: (
            thanks_page(s, matter.thanks, matter.review_url) if matter.thanks else None
        ),
        "more_books": lambda: more_books_page(s, matter),
        "about": lambda: about_page(s, matter, logo),
    }
    pages[kind]()
