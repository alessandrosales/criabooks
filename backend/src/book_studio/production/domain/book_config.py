"""Print/processing configuration of one book (ported from v1 ``config.py``).

In v2 this is derived from a Publication (settings + briefing + print profile)
by ``production.application``; it is not loaded from YAML anymore.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CaptionConfig(BaseModel):
    enabled: bool = False
    style: Literal["balloon", "caption"] = "balloon"
    position: Literal["top", "bottom"] = "bottom"
    font_family: Literal["sans", "serif", "mono"] = "sans"
    bold: bool = False
    font_size_ratio: float = Field(default=0.032, ge=0.01, le=0.08)
    band_ratio: float = Field(default=0.16, ge=0.08, le=0.35)


class ProcessingConfig(BaseModel):
    threshold: Literal["adaptive", "otsu", "fixed"] = "adaptive"
    fixed_threshold: int = Field(default=160, ge=0, le=255)
    denoise: bool = True
    min_component_px: int = Field(default=24, ge=0)
    crop_to_content: bool = True
    target_inner_margin_ratio: float = Field(default=0.06, ge=0.0, le=0.4)
    max_upscale: float = Field(default=2.0, ge=1.0, le=4.0)


PageSizeName = Literal[
    "letter_8.5x11",
    "a4",
    "square_8x8",
    "square_8.5x8.5",
    "square_8.25x8.25",
    "6x9",
    "8x10",
    "5x8",
    "a5",
    "b6_jp",
    "manga_5x7.5",
    "formatinho_13.5x19",
    "americano_17x26",
    "br_21x28",
]

PAGE_SIZES_IN: dict[str, tuple[float, float]] = {
    "letter_8.5x11": (8.5, 11.0),
    "a4": (8.27, 11.69),
    "square_8x8": (8.0, 8.0),
    "square_8.5x8.5": (8.5, 8.5),
    "square_8.25x8.25": (8.25, 8.25),
    "6x9": (6.0, 9.0),
    "8x10": (8.0, 10.0),
    "5x8": (5.0, 8.0),
    # Metric formats, converted from millimetres.
    "a5": (round(148 / 25.4, 3), round(210 / 25.4, 3)),
    "b6_jp": (round(128 / 25.4, 3), round(182 / 25.4, 3)),
    "manga_5x7.5": (5.0, 7.5),
    "formatinho_13.5x19": (round(135 / 25.4, 3), round(190 / 25.4, 3)),
    "americano_17x26": (round(170 / 25.4, 3), round(260 / 25.4, 3)),
    "br_21x28": (round(210 / 25.4, 3), round(280 / 25.4, 3)),
}


class BookConfig(BaseModel):
    title: str = "Untitled Coloring Book"
    subtitle: str = ""
    author: str = ""
    language: str = "en"

    page_size: PageSizeName = "letter_8.5x11"
    # Trim sizes that are not in PAGE_SIZES_IN (US comic, 7x10, B6...): the exact size wins
    # over ``page_size``, which then only holds the nearest tabulated one.
    trim_override_in: tuple[float, float] | None = None
    trim_key: str = ""
    margin_inner_in: float = Field(default=0.75, ge=0.0)
    margin_outer_in: float = Field(default=0.5, ge=0.0)
    margin_top_in: float = Field(default=0.5, ge=0.0)
    margin_bottom_in: float = Field(default=0.5, ge=0.0)
    bleed_in: float = Field(default=0.125, ge=0.0, le=0.5)
    dpi: int = Field(default=300, ge=150, le=600)

    theme: str = ""
    audience: str = ""
    style: str = "clean line art, thick outlines, large areas to color"
    prompt_suffix: str = "white background, no shading, no text, no color, black lines only"
    negative_prompt: str = "color, gradient, shading, gray, text, watermark, noise"

    pages: int = Field(default=24, ge=1, le=500)
    include_title_page: bool = True
    include_belongs_to_page: bool = False
    include_color_test_page: bool = False
    blank_verso: bool = False
    provider: str = "openai"
    model: str = "gpt-image-1"
    candidates: int = Field(default=1, ge=1, le=4)
    seed: int | None = None

    processing: ProcessingConfig = Field(default_factory=ProcessingConfig)
    caption: CaptionConfig = Field(default_factory=CaptionConfig)

    @property
    def trim_size_in(self) -> tuple[float, float]:
        return self.trim_override_in or PAGE_SIZES_IN[self.page_size]

    @property
    def size_key(self) -> str:
        """Name of the chosen trim size, tabulated or not."""
        return self.trim_key or self.page_size

    @property
    def page_size_pt(self) -> tuple[float, float]:
        w, h = self.trim_size_in
        return (w * 72.0, h * 72.0)

    @property
    def bleed_size_pt(self) -> tuple[float, float]:
        w, h = self.page_size_pt
        return (w + 2 * self.bleed_in * 72.0, h + 2 * self.bleed_in * 72.0)

    @property
    def image_px(self) -> tuple[int, int]:
        """Full-bleed image size in pixels at the configured DPI."""
        w_in, h_in = self.trim_size_in
        b = self.bleed_in
        return (
            round((w_in + 2 * b) * self.dpi),
            round((h_in + 2 * b) * self.dpi),
        )

    @property
    def safe_area_in(self) -> tuple[float, float]:
        """Usable area (trim minus margins) in inches."""
        w, h = self.trim_size_in
        return (
            w - self.margin_inner_in - self.margin_outer_in,
            h - self.margin_top_in - self.margin_bottom_in,
        )
