"""Ports of the production context."""

from pathlib import Path
from typing import Literal, Protocol

ColorMode = Literal["cmyk", "gray"]


class PdfxConverter(Protocol):
    """PDF/X-3 conversion for print shops (Ghostscript adapter in ``infrastructure``)."""

    def available(self) -> bool: ...

    def convert(self, src: Path, dst: Path, *, mode: ColorMode, title: str) -> Path: ...
