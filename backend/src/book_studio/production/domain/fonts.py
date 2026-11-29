"""TrueType faces embedded in every PDF and used for every rasterised text page.

KDP requires embedded fonts, and ReportLab's built-in Helvetica/Times are never embedded.
Latin scripts use the bundled Liberation faces (SIL OFL). Japanese needs a CJK TrueType
face that is too large to bundle: it is looked up on the system or in ``CBG_CJK_FONT``.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path
from typing import Literal

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

Family = Literal["sans", "serif"]
Style = Literal["regular", "bold", "italic"]

_ASSETS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
_LATIN: dict[tuple[Family, Style], str] = {
    ("sans", "regular"): "LiberationSans-Regular.ttf",
    ("sans", "bold"): "LiberationSans-Bold.ttf",
    ("sans", "italic"): "LiberationSans-Italic.ttf",
    ("serif", "regular"): "LiberationSerif-Regular.ttf",
    ("serif", "bold"): "LiberationSerif-Bold.ttf",
    ("serif", "italic"): "LiberationSerif-Italic.ttf",
}
_CJK_CANDIDATES = (  # proportional faces first: fixed-width Latin looks typewritten
    "/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf",
    "/usr/share/fonts/truetype/ipafont-gothic/ipagp.ttf",
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
    "/usr/share/fonts/truetype/ipafont-gothic/ipag.ttf",
    "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
    "/usr/share/fonts/truetype/takao-gothic/TakaoPGothic.ttf",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/msgothic.ttc",
)
_CJK_NAME = "BookStudio-CJK"


def needs_cjk(language: str) -> bool:
    return (language or "").lower().startswith(("ja", "zh", "ko"))


@cache
def _cjk_path() -> Path | None:
    configured = os.environ.get("CBG_CJK_FONT", "").strip()
    for candidate in (configured, *_CJK_CANDIDATES):
        if candidate and candidate.endswith(".ttf") and Path(candidate).is_file():
            return Path(candidate)
    return None


def missing_font(language: str) -> str | None:
    """Why this language cannot be typeset, or ``None`` when its font is available."""
    if needs_cjk(language) and _cjk_path() is None:
        return (
            "Nenhuma fonte japonesa TrueType encontrada: instale o pacote fonts-ipafont-gothic "
            "ou aponte CBG_CJK_FONT para um arquivo .ttf."
        )
    return None


def font_path(language: str, family: Family = "sans", style: Style = "regular") -> Path:
    if needs_cjk(language):
        cjk = _cjk_path()
        if cjk is not None:
            return cjk
    return _ASSETS / _LATIN[(family, style)]


@cache
def _register(name: str, path: str) -> str:
    pdfmetrics.registerFont(TTFont(name, path))
    return name


def pdf_font(language: str, family: Family = "sans", style: Style = "regular") -> str:
    """Registers (once) the face for ``language`` with ReportLab and returns its name."""
    path = font_path(language, family, style)
    if path.parent != _ASSETS:
        return _register(_CJK_NAME, str(path))
    return _register(path.stem, str(path))
