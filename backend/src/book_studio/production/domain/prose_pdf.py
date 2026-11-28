"""Long-form prose book PDF typesetter with figures, front matter, TOC and widow/orphan control."""

from __future__ import annotations

import html
import io
from collections.abc import Sequence
from typing import Any

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    Image as RLImage,
)
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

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
) -> bytes:
    """Typesets a printable prose book PDF with title page, credits, chapters and inline figures."""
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
    )

    title_style = ParagraphStyle(
        "BookTitle",
        fontName="Times-Bold",
        fontSize=24,
        leading=30,
        alignment=TA_CENTER,
        spaceAfter=14,
    )
    author_style = ParagraphStyle(
        "BookAuthor",
        fontName="Times-Italic",
        fontSize=13,
        leading=18,
        alignment=TA_CENTER,
    )
    credits_style = ParagraphStyle(
        "Credits",
        fontName="Times-Roman",
        fontSize=9,
        leading=13,
        spaceAfter=6,
    )
    chapter_title_style = ParagraphStyle(
        "ChapterTitle",
        fontName="Times-Bold",
        fontSize=16,
        leading=22,
        spaceBefore=36,
        spaceAfter=18,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName="Times-Roman",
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
        fontName="Times-Italic",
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
    story.append(Spacer(1, page_h * 0.55))
    story.append(Paragraph(html.escape(title), credits_style))
    if author.strip():
        story.append(Paragraph(f"Copyright © {html.escape(author.strip())}", credits_style))
    if isbn.strip():
        story.append(Paragraph(f"ISBN: {html.escape(isbn.strip())}", credits_style))
    story.append(Paragraph("Composto com Criabooks.", credits_style))
    story.append(PageBreak())

    # 3. Optional dedication
    if dedication.strip():
        story.append(Spacer(1, page_h * 0.3))
        story.append(Paragraph(html.escape(dedication.strip()), author_style))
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

    front_matter_pages = 3 if has_cover_page else 2
    max_page = [0]

    def _on_page(canv: rl_canvas.Canvas, doc_obj: SimpleDocTemplate) -> None:
        page_num = canv.getPageNumber()
        if page_num > max_page[0]:
            max_page[0] = page_num
        # Suppress folio on front-matter pages (cover, title, credits)
        if page_num <= front_matter_pages:
            return
        canv.saveState()
        canv.setFont("Times-Roman", 9)
        canv.drawCentredString(page_w / 2, 0.45 * inch, str(page_num))
        if open_on_recto and page_num % 2 == 1:
            canv.drawRightString(page_w - 0.72 * inch, page_h - 0.48 * inch, title[:48])
        canv.restoreState()

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    if page_count_out is not None:
        page_count_out.append(max_page[0])
    return buf.getvalue()
