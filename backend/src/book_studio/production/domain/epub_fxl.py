"""EPUB 3 Fixed-Layout (``epub_fxl``) packager with LTR and RTL (manga) support (Fase 5)."""

from __future__ import annotations

import html
import io
import uuid
import zipfile
from collections.abc import Sequence

from PIL import Image


def compose_epub_fxl(
    *,
    title: str,
    language: str,
    page_pngs: Sequence[bytes],
    reading_direction: str = "ltr",
    author: str = "Criabooks",
    cover_png: bytes | None = None,
) -> bytes:
    """Builds a valid EPUB 3 Fixed-Layout package with ``page-progression-direction``."""
    book_uid = f"urn:uuid:{uuid.uuid4()}"
    progression = "rtl" if reading_direction == "rtl" else "ltr"
    safe_title = html.escape(title)
    safe_author = html.escape(author or "Criabooks")
    safe_lang = html.escape(language or "pt-BR")

    # Determine viewport dimensions from the first page
    vw, vh = 1500, 2100
    if page_pngs:
        with Image.open(io.BytesIO(page_pngs[0])) as first:
            vw, vh = first.size

    manifest_items: list[str] = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
    ]
    if cover_png is not None:
        # Declared as the cover image so Kindle and other stores show it as the book thumbnail.
        manifest_items.append(
            '<item id="cover-image" href="images/cover.png" media-type="image/png" '
            'properties="cover-image"/>'
        )
    spine_items: list[str] = []
    nav_links: list[str] = []

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        # EPUB spec: mimetype must be first and stored uncompressed
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)

        container_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
            "  <rootfiles>\n"
            '    <rootfile full-path="OEBPS/content.opf" '
            'media-type="application/oebps-package+xml"/>\n'
            "  </rootfiles>\n"
            "</container>\n"
        )
        zf.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)

        if cover_png is not None:
            zf.writestr("OEBPS/images/cover.png", cover_png, compress_type=zipfile.ZIP_DEFLATED)

        for idx, png in enumerate(page_pngs, start=1):
            img_name = f"images/page-{idx:03d}.png"
            xhtml_name = f"page-{idx:03d}.xhtml"
            manifest_items.append(
                f'<item id="img-{idx:03d}" href="{img_name}" media-type="image/png"/>'
            )
            manifest_items.append(
                f'<item id="page-{idx:03d}" href="{xhtml_name}" media-type="application/xhtml+xml"/>'
            )
            spine_items.append(f'<itemref idref="page-{idx:03d}"/>')
            nav_links.append(f'<li><a href="{xhtml_name}">Página {idx}</a></li>')

            zf.writestr(f"OEBPS/{img_name}", png, compress_type=zipfile.ZIP_DEFLATED)
            page_xhtml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<html xmlns="http://www.w3.org/1999/xhtml">\n'
                "<head>\n"
                f"  <title>{safe_title} - {idx}</title>\n"
                f'  <meta name="viewport" content="width={vw}, height={vh}"/>\n'
                "  <style>html,body{margin:0;padding:0;width:100%;height:100%;background:#fff;}"
                "img{display:block;width:100%;height:100%;object-fit:contain;}</style>\n"
                "</head>\n"
                f'<body><img src="{img_name}" alt="Página {idx}"/></body>\n'
                "</html>\n"
            )
            zf.writestr(f"OEBPS/{xhtml_name}", page_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        nav_xhtml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">\n'
            f"<head><title>{safe_title}</title></head>\n"
            "<body>\n"
            f'  <nav epub:type="toc"><h1>{safe_title}</h1><ol>{"".join(nav_links)}</ol></nav>\n'
            "</body>\n"
            "</html>\n"
        )
        zf.writestr("OEBPS/nav.xhtml", nav_xhtml, compress_type=zipfile.ZIP_DEFLATED)

        opf = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
            'unique-identifier="bookid" prefix="rendition: http://www.idpf.org/vocab/rendition/#">\n'
            '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
            f'    <dc:identifier id="bookid">{book_uid}</dc:identifier>\n'
            f"    <dc:title>{safe_title}</dc:title>\n"
            f"    <dc:creator>{safe_author}</dc:creator>\n"
            f"    <dc:language>{safe_lang}</dc:language>\n"
            '    <meta property="rendition:layout">pre-paginated</meta>\n'
            '    <meta property="rendition:orientation">auto</meta>\n'
            '    <meta property="rendition:spread">none</meta>\n'
            + ('    <meta name="cover" content="cover-image"/>\n' if cover_png is not None else "")
            + "  </metadata>\n"
            f"  <manifest>\n    {'\n    '.join(manifest_items)}\n  </manifest>\n"
            f'  <spine page-progression-direction="{progression}">\n'
            f"    {'\n    '.join(spine_items)}\n"
            "  </spine>\n"
            "</package>\n"
        )
        zf.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)

    return buf.getvalue()
