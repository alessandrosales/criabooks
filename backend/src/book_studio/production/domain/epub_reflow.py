"""EPUB 3 Reflowable (``epub_reflow``) packager for conventional prose books with figures."""

from __future__ import annotations

import html
import uuid
import zipfile
from collections.abc import Sequence
from typing import Any


def compose_epub_reflow(
    *,
    title: str,
    author: str,
    language: str,
    chapters: Sequence[dict[str, Any]],
    isbn: str = "",
    dedication: str = "",
) -> bytes:
    """Builds a valid EPUB 3 Reflowable package with semantic chapters, CSS and inline figures."""
    import io

    book_uid = f"urn:isbn:{isbn.strip()}" if isbn.strip() else f"urn:uuid:{uuid.uuid4()}"
    safe_title = html.escape(title)
    safe_author = html.escape(author.strip() or "Book Studio")
    safe_lang = html.escape(language or "pt-BR")

    manifest: list[str] = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="css" href="styles.css" media-type="text/css"/>',
    ]
    spine: list[str] = []
    nav_items: list[str] = []

    css = (
        "body{font-family:Georgia,serif;line-height:1.6;margin:1.2em;color:#181a24;}\n"
        "h1{font-size:1.6em;margin:1.5em 0 0.8em;page-break-before:always;}\n"
        "p{text-indent:1.4em;margin:0 0 0.4em;text-align:justify;}\n"
        "p.first{text-indent:0;}\n"
        "figure{margin:1.4em 0;text-align:center;page-break-inside:avoid;}\n"
        "figure img{max-width:100%;height:auto;}\n"
        "figcaption{font-size:0.85em;font-style:italic;margin-top:0.4em;}\n"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)

        container = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
            "  <rootfiles>\n"
            '    <rootfile full-path="OEBPS/content.opf" '
            'media-type="application/oebps-package+xml"/>\n'
            "  </rootfiles>\n"
            "</container>\n"
        )
        zf.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OEBPS/styles.css", css, compress_type=zipfile.ZIP_DEFLATED)

        if dedication.strip():
            manifest.append(
                '<item id="dedication" href="dedication.xhtml" media-type="application/xhtml+xml"/>'
            )
            spine.append('<itemref idref="dedication"/>')
            ded_xhtml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                f'<head><title>Dedicatória</title><link rel="stylesheet" href="styles.css"/></head>\n'
                f'<body><p class="first"><em>{html.escape(dedication.strip())}</em></p></body>\n'
                "</html>\n"
            )
            zf.writestr("OEBPS/dedication.xhtml", ded_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        for idx, ch in enumerate(chapters, start=1):
            ch_title = str(ch.get("title") or f"Capítulo {idx}")
            safe_ch = html.escape(ch_title)
            fname = f"chapter-{idx:03d}.xhtml"
            manifest.append(
                f'<item id="ch-{idx:03d}" href="{fname}" media-type="application/xhtml+xml"/>'
            )
            spine.append(f'<itemref idref="ch-{idx:03d}"/>')
            nav_items.append(f'<li><a href="{fname}">{safe_ch}</a></li>')

            body_text = str(ch.get("body") or "").strip()
            paras = [p.strip() for p in body_text.split("\n\n") if p.strip()]
            body_html = [
                f'<p class="{"first" if i == 0 else ""}">{html.escape(p)}</p>'
                for i, p in enumerate(paras)
            ]

            fig_bytes = ch.get("figure_bytes")
            if isinstance(fig_bytes, bytes) and fig_bytes:
                img_href = f"images/fig-{idx:03d}.png"
                manifest.append(
                    f'<item id="fig-{idx:03d}" href="{img_href}" media-type="image/png"/>'
                )
                zf.writestr(f"OEBPS/{img_href}", fig_bytes, compress_type=zipfile.ZIP_DEFLATED)
                alt = html.escape(str(ch.get("figure_alt") or ch.get("figure_caption") or ch_title))
                cap = html.escape(str(ch.get("figure_caption") or ""))
                cap_html = f"<figcaption>{cap}</figcaption>" if cap else ""
                body_html.append(f'<figure><img src="{img_href}" alt="{alt}"/>{cap_html}</figure>')

            ch_xhtml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                f'<head><title>{safe_ch}</title><link rel="stylesheet" href="styles.css"/></head>\n'
                f"<body><h1>{safe_ch}</h1>\n{''.join(body_html)}\n</body>\n"
                "</html>\n"
            )
            zf.writestr(f"OEBPS/{fname}", ch_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        nav_xhtml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
            f"<head><title>{safe_title}</title></head>\n"
            f'<body><nav epub:type="toc"><h1>Sumário</h1><ol>{"".join(nav_items)}</ol></nav></body>\n'
            "</html>\n"
        )
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        opf = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">\n'
            '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            f'    <dc:identifier id="bookid">{book_uid}</dc:identifier>\n'
            f"    <dc:title>{safe_title}</dc:title>\n"
            f"    <dc:creator>{safe_author}</dc:creator>\n"
            f"    <dc:language>{safe_lang}</dc:language>\n"
            "  </metadata>\n"
            f"  <manifest>\n    {'\n    '.join(manifest)}\n  </manifest>\n"
            f"  <spine>\n    {'\n    '.join(spine)}\n  </spine>\n"
            "</package>\n"
        )
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)

    return buf.getvalue()
