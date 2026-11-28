"""Comic/manga/webtoon panel compositor, speech balloons, screentone, and webtoon_strip channel.

Pure PIL rendering with zero dependency on ``kinds`` (ADR-0012).
"""

from __future__ import annotations

import io
import zipfile
from collections.abc import Sequence
from typing import Any

from PIL import Image, ImageDraw, ImageOps

from book_studio.production.domain.caption import _font, _wrap

COMIC_W = 1500
COMIC_H = 2100
COMIC_MARGIN = 72
GUTTER = 26
INK = (18, 18, 18)

# Normalized panel rectangles (x, y, w, h) in LTR reading order.
# When reading_direction == "rtl", x coordinates are mirrored (1 - x - w) so panel 1 is top-right.
PANEL_LAYOUTS: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "full_1": ((0.0, 0.0, 1.0, 1.0),),
    "grid_4": (
        (0.0, 0.0, 0.49, 0.49),
        (0.51, 0.0, 0.49, 0.49),
        (0.0, 0.51, 0.49, 0.49),
        (0.51, 0.51, 0.49, 0.49),
    ),
    "dramatic_4": (
        (0.0, 0.0, 1.0, 0.32),
        (0.0, 0.34, 0.49, 0.32),
        (0.51, 0.34, 0.49, 0.32),
        (0.0, 0.68, 1.0, 0.32),
    ),
    "action_5": (
        (0.0, 0.0, 0.62, 0.33),
        (0.64, 0.0, 0.36, 0.33),
        (0.0, 0.35, 0.38, 0.31),
        (0.40, 0.35, 0.60, 0.31),
        (0.0, 0.68, 1.0, 0.32),
    ),
    "grid_6": (
        (0.0, 0.0, 0.49, 0.32),
        (0.51, 0.0, 0.49, 0.32),
        (0.0, 0.34, 0.49, 0.32),
        (0.51, 0.34, 0.49, 0.32),
        (0.0, 0.68, 0.49, 0.32),
        (0.51, 0.68, 0.49, 0.32),
    ),
    "splash_2": (
        (0.0, 0.0, 1.0, 0.66),
        (0.0, 0.68, 1.0, 0.32),
    ),
    "widescreen_3": (
        (0.0, 0.0, 1.0, 0.32),
        (0.0, 0.34, 1.0, 0.32),
        (0.0, 0.68, 1.0, 0.32),
    ),
}


BLEED_LAYOUTS = frozenset({"full_1"})


def panel_rects(
    layout: str, *, reading_direction: str = "ltr"
) -> list[tuple[float, float, float, float]]:
    """Returns normalized panel rectangles ordered in the publication's reading direction."""
    base = PANEL_LAYOUTS.get(layout, PANEL_LAYOUTS["dramatic_4"])
    if reading_direction == "rtl":
        return [(round(1.0 - x - w, 4), y, w, h) for x, y, w, h in base]
    return list(base)


def panel_box(
    layout: str,
    index: int,
    *,
    reading_direction: str = "ltr",
    width: int = COMIC_W,
    height: int = COMIC_H,
) -> tuple[int, int, int, int]:
    """Pixel box (x0, y0, x1, y1) of one panel on the composed page."""
    nx, ny, nw, nh = panel_rects(layout, reading_direction=reading_direction)[index]
    if layout in BLEED_LAYOUTS:  # full-page illustration: edge to edge, no gutter
        return 0, 0, width, height
    inner_w = width - 2 * COMIC_MARGIN
    inner_h = height - 2 * COMIC_MARGIN
    x0 = int(COMIC_MARGIN + nx * inner_w)
    y0 = int(COMIC_MARGIN + ny * inner_h)
    pw = max(120, int(nw * inner_w) - GUTTER // 2)
    ph = max(120, int(nh * inner_h) - GUTTER // 2)
    return x0, y0, x0 + pw, y0 + ph


def panel_size(layout: str, index: int, *, long_side: int = 1536) -> tuple[int, int]:
    """Generation size for a panel: the panel's own aspect ratio, scaled to ``long_side``."""
    x0, y0, x1, y1 = panel_box(layout, index)
    w, h = x1 - x0, y1 - y0
    scale = long_side / max(w, h)
    return max(256, int(w * scale)), max(256, int(h * scale))


def apply_screentone(image: Image.Image) -> Image.Image:
    """Converts a panel image into crisp B&W manga with subtle ordered halftone dithering."""
    gray = ImageOps.autocontrast(image.convert("L"), cutoff=2)
    # Ordered Bayer-like halftone via PIL's FLOYDSTEINBERG on a high-contrast grayscale keeps
    # crisp linework without moire patterns when printed.
    bw = gray.convert("1", dither=Image.Dither.FLOYDSTEINBERG)
    return bw.convert("RGB")


def _draw_balloon(
    draw: ImageDraw.ImageDraw,
    text: str,
    style: str,
    box: tuple[int, int, int, int],
) -> None:
    """Draws a speech, thought, shout, or narration balloon inside ``box``."""
    x0, y0, x1, y1 = box
    bw = max(80, x1 - x0)
    bh = max(48, y1 - y0)
    pad = 16
    font_size = max(18, min(28, int(bh * 0.24)))
    font = _font(font_size, "sans")
    lines = _wrap(draw, text.strip(), font, bw - 2 * pad)
    while len(lines) * font_size * 1.25 > bh - 2 * pad and font_size > 14:
        font_size -= 2
        font = _font(font_size, "sans")
        lines = _wrap(draw, text.strip(), font, bw - 2 * pad)

    if style == "narration":
        draw.rectangle((x0, y0, x1, y1), fill=(252, 248, 228), outline=INK, width=3)
    elif style == "shout":
        draw.rounded_rectangle(
            (x0, y0, x1, y1), radius=14, fill=(255, 255, 255), outline=INK, width=5
        )
    else:
        draw.rounded_rectangle(
            (x0, y0, x1, y1), radius=min(36, bh // 2), fill=(255, 255, 255), outline=INK, width=3
        )
        # Speech tail pointing down into the panel
        tail_x = x0 + bw // 3
        draw.polygon(
            [(tail_x - 10, y1 - 2), (tail_x + 12, y1 - 2), (tail_x - 4, y1 + 20)],
            fill=(255, 255, 255),
            outline=INK,
        )
        draw.line((tail_x - 8, y1, tail_x + 10, y1), fill=(255, 255, 255), width=4)

    line_h = font_size * 1.22
    total_h = len(lines) * line_h
    cy = y0 + (bh - total_h) / 2
    for idx, line in enumerate(lines):
        draw.text(((x0 + x1) / 2, cy + idx * line_h), line, fill=INK, font=font, anchor="mt")


def compose_comic_page(
    *,
    layout: str,
    panels: Sequence[dict[str, Any]],
    panel_images: Sequence[Image.Image | None],
    reading_direction: str = "ltr",
    screentone: bool = False,
    width: int = COMIC_W,
    height: int = COMIC_H,
) -> bytes:
    """Composes a full comic/manga page: panel grid, art and screentone.

    Panels with AI art arrive already lettered (the image model draws balloons, captions
    and SFX where they fit the scene), so nothing is drawn over them. Balloons and SFX are
    only laid out here for storyboard panels, which have no art yet.
    """
    canvas = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    rects = panel_rects(layout, reading_direction=reading_direction)

    for idx in range(len(rects)):
        x0, y0, x1, y1 = panel_box(
            layout, idx, reading_direction=reading_direction, width=width, height=height
        )
        pw, ph = x1 - x0, y1 - y0

        art = panel_images[idx] if idx < len(panel_images) else None
        panel_data = panels[idx] if idx < len(panels) else {}

        if art is not None:
            fitted = ImageOps.fit(art.convert("RGB"), (pw, ph), method=Image.Resampling.LANCZOS)
            if screentone:
                fitted = apply_screentone(fitted)
            canvas.paste(fitted, (x0, y0))
        else:
            bg = (244, 245, 247) if not screentone else (248, 248, 248)
            draw.rectangle((x0, y0, x1, y1), fill=bg)
            prompt = str(panel_data.get("prompt", "")).strip()
            badge_font = _font(22, "sans")
            draw.text((x0 + 18, y0 + 16), f"#{idx + 1}", fill=(120, 125, 138), font=badge_font)
            if prompt:
                p_font = _font(20, "sans")
                lines = _wrap(draw, prompt, p_font, pw - 48)[:5]
                for li, line in enumerate(lines):
                    draw.text(
                        (x0 + 24, y0 + ph // 2 - 40 + li * 28),
                        line,
                        fill=(110, 115, 128),
                        font=p_font,
                    )

        # Crisp panel border (full-page illustrations bleed, no border)
        if layout not in BLEED_LAYOUTS:
            draw.rectangle((x0, y0, x1, y1), outline=INK, width=5)
        if art is not None:
            continue

        # Storyboard only: speech balloons ordered by reading direction (RTL starts top-right, LTR starts top-left)
        balloons = panel_data.get("balloons") or []
        for b_idx, b in enumerate(balloons[:2]):
            b_text = str(b.get("text", "")).strip()
            if not b_text:
                continue
            b_style = str(b.get("style", "speech"))
            bw = min(int(pw * 0.52), 420)
            bh = min(int(ph * 0.34), 150)
            if reading_direction == "rtl":
                bx0 = (x1 - bw - 18) if b_idx == 0 else (x0 + 18)
            else:
                bx0 = (x0 + 18) if b_idx == 0 else (x1 - bw - 18)
            by0 = y0 + 18 if b_idx == 0 else min(y1 - bh - 26, y0 + bh + 34)
            _draw_balloon(draw, b_text, b_style, (bx0, by0, bx0 + bw, by0 + bh))

        sfx = str(panel_data.get("sfx", "")).strip()
        if sfx:
            sfx_font = _font(38, "sans")
            draw.text((x1 - 24, y1 - 24), sfx.upper(), fill=INK, font=sfx_font, anchor="rb")

    buf = io.BytesIO()
    canvas.save(buf, format="PNG", dpi=(300, 300))
    return buf.getvalue()


def compose_webtoon_strip(
    *,
    panel_images: Sequence[Image.Image],
    channel_width: int = 800,
    slice_max_height: int = 1280,
    gutter_px: int = 90,
) -> bytes:
    """Packs vertical webtoon panels into smart-sliced JPG strips (<= 1280px) inside a ZIP."""
    slices: list[Image.Image] = []
    current_parts: list[Image.Image] = []
    current_h = 0

    def flush() -> None:
        nonlocal current_parts, current_h
        if not current_parts:
            return
        strip = Image.new("RGB", (channel_width, current_h), (255, 255, 255))
        y = 0
        for part in current_parts:
            strip.paste(part, (0, y))
            y += part.height + gutter_px
        slices.append(strip)
        current_parts = []
        current_h = 0

    for img in panel_images:
        ratio = channel_width / max(1, img.width)
        target_h = max(100, min(slice_max_height, int(img.height * ratio)))
        resized = img.convert("RGB").resize((channel_width, target_h), Image.Resampling.LANCZOS)
        needed = target_h if not current_parts else current_h + gutter_px + target_h
        if current_parts and needed > slice_max_height:
            flush()
        current_parts.append(resized)
        current_h = target_h if len(current_parts) == 1 else current_h + gutter_px + target_h

    flush()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, sl in enumerate(slices, start=1):
            img_buf = io.BytesIO()
            sl.save(img_buf, format="JPEG", quality=90, optimize=True)
            zf.writestr(f"slice-{idx:03d}.jpg", img_buf.getvalue())
    return buf.getvalue()
