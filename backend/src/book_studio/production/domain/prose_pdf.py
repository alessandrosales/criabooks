"""Long-form prose book PDF typesetter with figures, front matter, TOC and widow/orphan control."""

from __future__ import annotations

import html
import io
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from reportlab.platypus import (
    Image as RLImage,
)

from book_studio.production.domain import fonts
from book_studio.production.domain.matter import DEFAULT_IMPRINT, text
from book_studio.production.domain.matter_layout import qr_matrix

TRIM_INCHES: dict[str, tuple[float, float]] = {
    "5x8": (5.0, 8.0),
    "5.5x8.5": (5.5, 8.5),
    "6x9": (6.0, 9.0),
    "7x10": (7.0, 10.0),
}


def compose_prose_pdf(
    *,
    title: str,
    author: str,
    chapters: Sequence[dict[str, Any]],
    trim: str = "6x9",
    font_size_pt: float = 11.0,
    isbn: str = "",
    dedication: str = "",
    open_on_recto: bool = True,
    cover_image: bytes | None = None,
    page_count_out: list[int] | None = None,
    language: str = "en",
    imprint: str = "",
    copyright_year: int | None = None,
    author_bio: str = "",
    include_copyright: bool = True,
    include_thanks: bool = False,
    review_url: str = "",
    more_books_url: str = "",
    welcome_title: str = "",
    welcome_text: str = "",
    thanks_title: str = "",
    thanks_text: str = "",
    include_about: bool = False,
    publisher_logo: Path | None = None,
) -> bytes:
    """Typesets a printable prose book PDF with title page, credits, chapters and inline figures."""
    roman = fonts.pdf_font(language, "serif")
    bold = fonts.pdf_font(language, "serif", "bold")
    italic = fonts.pdf_font(language, "serif", "italic")
    w_in, h_in = TRIM_INCHES.get(trim, (6.0, 9.0))
    page_w, page_h = w_in * inch, h_in * inch
    buf = io.BytesIO()

    doc = SimpleDocTemplate(
        buf,
        pagesize=(page_w, page_h),
        leftMargin=0.78 * inch,
        rightMargin=0.72 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
        title=title,
        author=author,
        initialFontName=roman,  # never the non-embedded Helvetica every page starts with
    )

    title_style = ParagraphStyle(
        "BookTitle",
        fontName=bold,
        fontSize=24,
        leading=30,
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    author_style = ParagraphStyle(
        "BookAuthor",
        fontName=italic,
        fontSize=13,
        leading=18,
        alignment=TA_CENTER,
    )
    credits_style = ParagraphStyle(
        "Credits",
        fontName=roman,
        fontSize=9,
        leading=13,
        spaceAfter=6,
    )
    chapter_title_style = ParagraphStyle(
        "ChapterTitle",
        fontName=bold,
        fontSize=16,
        leading=22,
        spaceBefore=36,
        spaceAfter=18,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName=roman,
        fontSize=font_size_pt,
        leading=font_size_pt * 1.38,
        alignment=TA_JUSTIFY,
        firstLineIndent=18,
        spaceAfter=4,
        allowWidows=0,
        allowOrphans=0,
    )
    first_para_style = ParagraphStyle(
        "FirstBody",
        parent=body_style,
        firstLineIndent=0,
    )
    caption_style = ParagraphStyle(
        "Caption",
        fontName=italic,
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        spaceBefore=4,
        spaceAfter=12,
    )

    story: list[Any] = []

    # 0. Optional front cover (reading PDF preview)
    has_cover_page = isinstance(cover_image, bytes) and bool(cover_image)
    if has_cover_page:
        assert cover_image is not None
        cov_img = RLImage(io.BytesIO(cover_image))
        cov_img._restrictSize(page_w - 1.5 * inch, page_h - 1.6 * inch)
        story.append(cov_img)
        story.append(PageBreak())

    # 1. Title page
    story.append(Spacer(1, page_h * 0.25))
    story.append(Paragraph(html.escape(title), title_style))
    if author.strip():
        story.append(Paragraph(html.escape(author.strip()), author_style))
    story.append(PageBreak())

    # 2. Credits / copyright page
    if include_copyright:
        _credits(
            story, page_h, credits_style, title, author, isbn, language, imprint, copyright_year
        )

    # 3. Optional dedication
    if dedication.strip():
        story.append(Spacer(1, page_h * 0.3))
        story.append(Paragraph(html.escape(dedication.strip()), author_style))
        story.append(PageBreak())

    # 3b. Optional welcome / note to the reader
    if welcome_text.strip():
        story.append(Spacer(1, page_h * 0.12))
        if welcome_title.strip():
            story.append(Paragraph(html.escape(welcome_title.strip()), chapter_title_style))
        for p_idx, para in enumerate(p.strip() for p in welcome_text.split("\n") if p.strip()):
            story.append(
                Paragraph(html.escape(para), first_para_style if p_idx == 0 else body_style)
            )
        story.append(PageBreak())

    # 4. Chapters
    max_img_w = page_w - 1.6 * inch
    max_img_h = page_h * 0.45

    for idx, ch in enumerate(chapters, start=1):
        ch_title = str(ch.get("title") or f"Capítulo {idx}")
        story.append(Paragraph(html.escape(ch_title), chapter_title_style))

        body_text = str(ch.get("body") or "").strip()
        paragraphs = [p.strip() for p in body_text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = ["(Capítulo ainda em rascunho.)"]
        for p_idx, para in enumerate(paragraphs):
            safe = html.escape(para).replace("\n", "<br/>")
            story.append(Paragraph(safe, first_para_style if p_idx == 0 else body_style))

        fig_bytes = ch.get("figure_bytes")
        if isinstance(fig_bytes, bytes) and fig_bytes:
            story.append(Spacer(1, 10))
            rl_img = RLImage(io.BytesIO(fig_bytes))
            rl_img._restrictSize(max_img_w, max_img_h)
            story.append(rl_img)
            cap = str(ch.get("figure_caption") or "").strip()
            if cap:
                story.append(Paragraph(html.escape(cap), caption_style))

        if idx < len(chapters):
            story.append(PageBreak())

    # 5. Closing pages: thank-you with the review request, more books, about the author
    if include_thanks:
        story.append(PageBreak())
        story.append(Spacer(1, page_h * 0.18))
        heading = thanks_title.strip() or text(language, "thanks_title")
        story.append(Paragraph(html.escape(heading), title_style))
        if thanks_text.strip():
            story.append(Paragraph(html.escape(thanks_text.strip()), author_style))
            story.append(Spacer(1, 10))
        story.append(Paragraph(html.escape(text(language, "review_ask")), author_style))
        if review_url.strip():
            story.extend(_qr_block(review_url, text(language, "scan_review"), caption_style))
    if more_books_url.strip():
        story.append(PageBreak())
        story.append(Spacer(1, page_h * 0.15))
        story.append(Paragraph(html.escape(text(language, "more_heading")), title_style))
        name = author.strip() or imprint.strip() or DEFAULT_IMPRINT
        story.append(Paragraph(html.escape(text(language, "more_by", name=name)), author_style))
        story.extend(_qr_block(more_books_url, text(language, "scan_more"), caption_style))
        story.append(Paragraph(html.escape(more_books_url.strip()), caption_style))
    if include_about:
        story.append(PageBreak())
        if author_bio.strip():
            heading = text(language, "about_author")
            story.append(Paragraph(html.escape(heading), chapter_title_style))
            for para in (p.strip() for p in author_bio.split("\n") if p.strip()):
                story.append(Paragraph(html.escape(para), first_para_style))
        else:
            story.append(Spacer(1, page_h * 0.15))
        publisher = imprint.strip() or DEFAULT_IMPRINT
        story.append(Paragraph(html.escape(text(language, "about_publisher")), chapter_title_style))
        if publisher_logo is not None and publisher_logo.exists():
            logo = RLImage(str(publisher_logo))
            logo._restrictSize(2.0 * inch, 0.9 * inch)
            logo.hAlign = "CENTER"
            story.extend([logo, Spacer(1, 10)])
        blurb = text(language, "publisher_text", imprint=publisher)
        story.append(Paragraph(html.escape(blurb), first_para_style))

    # Unnumbered pages before chapter one: cover, title, copyright, dedication, welcome.
    front_matter_pages = (
        1
        + int(include_copyright)
        + int(has_cover_page)
        + int(bool(dedication.strip()))
        + int(bool(welcome_text.strip()))
    )
    max_page = [0]

    def _on_page(canv: rl_canvas.Canvas, doc_obj: SimpleDocTemplate) -> None:
        page_num = canv.getPageNumber()
        if page_num > max_page[0]:
            max_page[0] = page_num
        if page_num <= front_matter_pages:
            return
        canv.saveState()
        canv.setFont(roman, 9)
        canv.drawCentredString(page_w / 2, 0.45 * inch, str(page_num))
        if open_on_recto and page_num % 2 == 1:
            canv.drawRightString(page_w - 0.72 * inch, page_h - 0.48 * inch, title[:48])
        canv.restoreState()

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    if page_count_out is not None:
        page_count_out.append(max_page[0])
    return buf.getvalue()


def _credits(
    story: list[Any],
    page_h: float,
    style: ParagraphStyle,
    title: str,
    author: str,
    isbn: str,
    language: str,
    imprint: str,
    copyright_year: int | None,
) -> None:
    """Copyright page, at the foot of the title page's verso."""
    story.append(Spacer(1, page_h * 0.45))
    story.append(Paragraph(html.escape(title), style))
    holder = author.strip() or imprint.strip() or DEFAULT_IMPRINT
    year = copyright_year or datetime.now(UTC).year
    rights = f"© {year} {holder}. {text(language, 'rights')}"
    story.append(Paragraph(html.escape(rights), style))
    story.append(Paragraph(html.escape(text(language, "notice")), style))
    if isbn.strip():
        story.append(Paragraph(f"ISBN {html.escape(isbn.strip())}", style))
    if imprint.strip():
        published = text(language, "published_by", imprint=imprint.strip())
        story.append(Paragraph(html.escape(published), style))
    story.append(Paragraph(html.escape(text(language, "created_with")), style))
    story.append(PageBreak())


class _QrFlowable(Flowable):  # type: ignore[misc]  # reportlab ships no stubs
    """A QR code drawn as plain squares (no font is ever declared)."""

    def __init__(self, url: str, size: float) -> None:
        super().__init__()
        self.matrix = qr_matrix(url)
        self.size = size
        self.hAlign = "CENTER"

    def wrap(self, available_width: float, available_height: float) -> tuple[float, float]:
        return self.size, self.size

    def draw(self) -> None:
        cell = self.size / len(self.matrix)
        self.canv.setFillColorRGB(0, 0, 0)
        for r, row in enumerate(self.matrix):
            for col, dark in enumerate(row):
                if dark:
                    y = self.size - (r + 1) * cell
                    self.canv.rect(col * cell, y, cell, cell, stroke=0, fill=1)


def _qr_block(url: str, caption: str, style: ParagraphStyle) -> list[Any]:
    qr = _QrFlowable(url.strip(), 1.3 * inch)
    return [Spacer(1, 18), qr, Paragraph(html.escape(caption), style)]
