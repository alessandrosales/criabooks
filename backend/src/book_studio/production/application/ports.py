"""Ports of the production context."""

from pathlib import Path
from typing import Literal, Protocol

ColorMode = Literal["cmyk", "gray"]


class PdfxConverter(Protocol):
    """PDF/X-3 conversion for print shops (Ghostscript adapter in ``infrastructure``)."""

    def available(self) -> bool: ...

    def convert(self, src: Path, dst: Path, *, mode: ColorMode, title: str) -> Path: ...


class PdfRasterizer(Protocol):
    """Renders PDF pages to PNG so a vision model can review them (Ghostscript adapter)."""

    def available(self) -> bool: ...

    def rasterize(self, src: Path, *, dpi: int, pages: list[int] | None = None) -> list[bytes]:
        """PNG bytes of the given 1-based pages (all pages when ``pages`` is None)."""
        ...
