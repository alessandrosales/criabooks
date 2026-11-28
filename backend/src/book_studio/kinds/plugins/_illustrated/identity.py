"""Generalized visual identity rules for illustrated books (Fase 5).

Shared by ``coloring_book``, ``manga``, ``webtoon`` and ``comic`` so cast consistency,
style anchors and character model sheets follow one contract across illustrated Kinds.
"""

from __future__ import annotations

import hashlib
from typing import Literal

from pydantic import BaseModel, Field
from pydantic.config import JsonDict

ReadingDirection = Literal["ltr", "rtl", "vertical"]

PROVIDER_MODEL_EXTRA: JsonDict = {
    "x-depends-on": "provider",
    "x-options-by": {
        "": [
            {"value": "", "label": "Padrão do provedor"},
            {"value": "gpt-5.4-mini", "label": "gpt-5.4-mini (ChatGPT)"},
            {"value": "gpt-5.4", "label": "gpt-5.4 (ChatGPT)"},
            {"value": "gpt-image-1", "label": "gpt-image-1 (OpenAI)"},
            {"value": "imagen-3.0-generate-002", "label": "imagen-3.0-generate-002 (Gemini)"},
        ],
        "codex": [
            {"value": "", "label": "Padrão (gpt-5.4-mini)"},
            {"value": "gpt-5.4-mini", "label": "gpt-5.4-mini"},
            {"value": "gpt-5.4", "label": "gpt-5.4"},
            {"value": "gpt-5.5", "label": "gpt-5.5"},
            {"value": "gpt-5.6-luna", "label": "gpt-5.6-luna"},
            {"value": "gpt-5.6-terra", "label": "gpt-5.6-terra"},
            {"value": "gpt-5.6-sol", "label": "gpt-5.6-sol"},
            {"value": "gpt-6-luna", "label": "gpt-6-luna"},
            {"value": "gpt-6-sol", "label": "gpt-6-sol"},
            {"value": "gpt-6.1-terra", "label": "gpt-6.1-terra"},
            {"value": "gpt-6.1-sol", "label": "gpt-6.1-sol"},
            {"value": "gpt-6.2-astra", "label": "gpt-6.2-astra"},
            {"value": "gpt-6.2-sol", "label": "gpt-6.2-sol"},
        ],
        "openai": [
            {"value": "", "label": "Padrão (gpt-image-1)"},
            {"value": "gpt-image-1", "label": "gpt-image-1"},
            {"value": "dall-e-3", "label": "dall-e-3"},
        ],
        "gemini": [
            {"value": "", "label": "Padrão (imagen-3.0-generate-002)"},
            {"value": "imagen-3.0-generate-002", "label": "imagen-3.0-generate-002"},
            {"value": "imagen-3.0-fast-generate-001", "label": "imagen-3.0-fast-generate-001"},
        ],
    },
}


class IllustratedCharacterSpec(BaseModel):
    """Portable visual spec for a recurring character across illustrated Kinds."""

    name: str
    description: str = ""
    outfit: str = ""
    signature_prop: str = ""
    always: list[str] = Field(default_factory=list)
    never: list[str] = Field(default_factory=list)


def character_fingerprint(name: str, description: str) -> str:
    payload = f"{name.strip().lower()}\n{description.strip()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def build_style_anchor_prompt(kind: str, style_prompt: str, world: str) -> str:
    """Builds a style-anchor prompt adapted to manga, webtoon, comic or picture book."""
    base_by_kind = {
        "manga": (
            "Japanese manga key visual in crisp black-and-white ink with classic halftone "
            "screentones, clean panel-ready linework, expressive character proportions, no text."
        ),
        "webtoon": (
            "Korean webtoon key visual in vibrant cel-shaded digital color, clean crisp lineart, "
            "cinematic lighting, vertical-scroll aesthetic, no text or speech bubbles."
        ),
        "comic": (
            "Western graphic novel key visual in rich editorial ink and full color, expressive "
            "dynamic shading, clean print-ready composition, no text or speech bubbles."
        ),
        "picture_book": (
            "Children's picture book key visual, warm full-color illustration with soft "
            "painterly textures, friendly rounded shapes, gentle lighting, no text."
        ),
    }
    base = base_by_kind.get(kind, "Clean editorial illustration key visual, no text.")
    parts = [base]
    if style_prompt.strip():
        parts.append(f"Style notes: {style_prompt.strip()}.")
    if world.strip():
        parts.append(f"World setting: {world.strip()}.")
    return " ".join(parts)


def build_character_sheet_prompt(kind: str, name: str, description: str, style_prompt: str) -> str:
    """Builds a character turnaround sheet prompt for consistent cast drawing."""
    medium = {
        "manga": "black-and-white manga ink with clean screentone shading",
        "webtoon": "full-color Korean webtoon cel-shaded digital art",
        "comic": "full-color Western comic book ink and color",
        "picture_book": "warm full-color children's picture book illustration",
    }.get(kind, "clean illustration")
    parts = [
        f"Character model turnaround sheet (front, 3/4, side views and 3 expressions) in {medium}.",
        f"Character: {name}.",
    ]
    if description.strip():
        parts.append(f"Appearance: {description.strip()}.")
    if style_prompt.strip():
        parts.append(f"Style: {style_prompt.strip()}.")
    parts.append("Plain light background, no text labels, consistent proportions.")
    return " ".join(parts)
