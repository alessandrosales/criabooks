"""Detect the caption font style from a text-style reference image.

The studio lets authors upload a picture of the text style they want. The image
is a typography sample, so we ask the connected text model to map it to the
fonts the caption renderer supports (sans / serif / mono) plus weight.
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, ValidationError

from book_studio.generation.application.llm import LLMError, call_text_llm

FontFamily = Literal["sans", "serif", "mono"]

_INSTRUCTIONS = (
    "You are a typography analyst for a children's coloring book. "
    "Return strict JSON only, with no prose."
)
_PROMPT = (
    "Analyze the text in this reference image. Pick the caption font family that "
    "best matches it: 'sans' for clean sans-serif letters, 'serif' when letters "
    "have visible serifs, or 'mono' for fixed-width/typewriter letters. Also say "
    "whether the text is bold. Return exactly: "
    '{"font_family": "sans|serif|mono", "bold": true|false}'
)


class TypographyStyle(BaseModel):
    font_family: FontFamily
    bold: bool = False


class TypographyDetectionError(RuntimeError):
    """Raised when the reference typography cannot be detected."""


def _parse(raw: str) -> TypographyStyle:
    text = raw.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        text = text[start : end + 1]
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise TypographyDetectionError("resposta de tipografia invalida") from exc
    try:
        return TypographyStyle.model_validate(data)
    except ValidationError as exc:
        raise TypographyDetectionError("resposta de tipografia invalida") from exc


def detect_typography(
    image: bytes,
    *,
    provider: str = "",
    model: str | None = None,
) -> TypographyStyle:
    """Return the caption font style that best matches the reference image."""
    try:
        raw = call_text_llm(_INSTRUCTIONS, _PROMPT, provider=provider, model=model, image=image)
    except LLMError as exc:
        raise TypographyDetectionError(str(exc)) from exc
    return _parse(raw)
