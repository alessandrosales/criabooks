"""Generalized visual identity rules for illustrated books (Fase 5).

Shared by ``coloring_book``, ``manga``, ``webtoon`` and ``comic`` so cast consistency,
style anchors and character model sheets follow one contract across illustrated Kinds.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field
from pydantic.config import JsonDict

ReadingDirection = Literal["ltr", "rtl", "vertical"]
DetailLevel = Literal["low", "medium", "high"]
DETAIL_LEVELS: tuple[DetailLevel, ...] = ("low", "medium", "high")


def default_detail_level(kind_or_category: str) -> DetailLevel:
    """Lower detail by default for manga/webtoon/manhwa so panels stay clean and readable."""
    if kind_or_category in {"manga", "webtoon", "manhwa"}:
        return "low"
    return "medium"


def parse_detail_level(raw: object, fallback_kind: str) -> DetailLevel:
    """Normalizes a stored/payload detail level, falling back to the kind's default."""
    if raw == "low":
        return "low"
    if raw == "medium":
        return "medium"
    if raw == "high":
        return "high"
    return default_detail_level(fallback_kind)


def detail_level_prompt(kind: str, detail_level: DetailLevel) -> str:
    """Returns explicit visual density guidance for the style anchor and panels."""
    manga_by_level: dict[DetailLevel, str] = {
        "low": (
            "Detail level: LOW. Clean, uncluttered manga panel art with crisp black ink lines, "
            "generous open white space, minimal selective halftone screentones, simple uncluttered "
            "backgrounds, no heavy crosshatching, no dense micro-details or crowded textures."
        ),
        "medium": (
            "Detail level: MEDIUM. Balanced serialized manga panel art with crisp ink linework, "
            "moderate halftone screentones, clear focal subject and readable backgrounds without "
            "visual clutter or excessive hatching."
        ),
        "high": (
            "Detail level: HIGH. Richly rendered seinen-style manga ink work with intricate "
            "lineart, layered halftone screentones, expressive crosshatching and detailed "
            "environments."
        ),
    }
    webtoon_by_level: dict[DetailLevel, str] = {
        "low": (
            "Detail level: LOW. Clean, uncluttered Korean webtoon/manhwa panel art with crisp "
            "lineart, simple flat cel-shading, light or softly suggested backgrounds, generous "
            "breathing room, no intricate textures or busy over-rendering."
        ),
        "medium": (
            "Detail level: MEDIUM. Balanced serialized Korean webtoon/manhwa art with crisp clean "
            "lineart, smooth cel-shading, clear lighting and readable environments without visual "
            "clutter."
        ),
        "high": (
            "Detail level: HIGH. Richly rendered webtoon/manhwa illustration with refined "
            "linework, layered lighting effects, detailed outfits and elaborate backgrounds."
        ),
    }
    generic_by_level: dict[DetailLevel, str] = {
        "low": (
            "Detail level: LOW. Clean, uncluttered illustration with clear bold shapes, simple "
            "backgrounds, light shading and generous breathing room; avoid intricate micro-details."
        ),
        "medium": (
            "Detail level: MEDIUM. Balanced editorial illustration with crisp linework, moderate "
            "shading and readable environments without overcrowding."
        ),
        "high": (
            "Detail level: HIGH. Richly detailed illustration with intricate linework, layered "
            "shading and textures, and elaborate environments."
        ),
    }
    if kind == "manga":
        return manga_by_level[detail_level]
    if kind in {"webtoon", "manhwa"}:
        return webtoon_by_level[detail_level]
    return generic_by_level[detail_level]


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


_PLUGINS_ROOT = Path(__file__).resolve().parents[1]
_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
_SHARED_PRESET_ALIASES: dict[str, tuple[str, ...]] = {
    "manga": ("manga",),
    "webtoon": ("manhwa",),
}

ANCHOR_REFERENCE_NOTE = (
    "The style reference image(s) are sample pages chosen by the author: copy ONLY their "
    "line weight, shading/screentone density, level of detail and visual aesthetic. "
    "Do NOT copy their characters, objects, scene or text."
)


def _kind_preset_dirs(kind: str) -> list[Path]:
    """Candidate directories holding sample reference images for ``kind``."""
    dirs = [
        _PLUGINS_ROOT / kind / "assets" / "presets",
        _PLUGINS_ROOT / kind / "assets" / "page-layouts",
    ]
    shared_root = _PLUGINS_ROOT / "coloring_book" / "assets" / "page-layouts"
    aliases = _SHARED_PRESET_ALIASES.get(kind, (kind,))
    for alias in aliases:
        dirs.append(shared_root / alias)
    return dirs


def kind_presets(kind: str) -> list[str]:
    """Keys (``kind/file``) of sample reference images shipped for ``kind``."""
    seen: set[str] = set()
    keys: list[str] = []
    for directory in _kind_preset_dirs(kind):
        if not directory.is_dir():
            continue
        for p in sorted(directory.iterdir()):
            if p.suffix.lower() not in _IMAGE_SUFFIXES:
                continue
            key = f"{kind}/{p.name}"
            if key not in seen:
                seen.add(key)
                keys.append(key)
    return keys


def kind_preset_path(key: str) -> Path | None:
    """Resolves a preset key to a file on disk, only if listed by ``kind_presets``."""
    kind, sep, name = key.partition("/")
    if not sep or not kind or not name or "/" in name or "\\" in name:
        return None
    for directory in _kind_preset_dirs(kind):
        candidate = directory / name
        if candidate.is_file() and candidate.suffix.lower() in _IMAGE_SUFFIXES:
            return candidate
    return None


def preset_label(key: str) -> str:
    stem = Path(key).stem
    return re.sub(r"^\d+-", "", stem).replace("-", " ").capitalize()


def build_style_anchor_prompt(
    kind: str,
    style_prompt: str,
    world: str,
    detail_level: DetailLevel | None = None,
    *,
    has_references: bool = False,
) -> str:
    """Builds a style-anchor prompt adapted to manga, webtoon, comic or picture book."""
    level = detail_level or default_detail_level(kind)
    base_by_kind = {
        "manga": (
            "Japanese manga interior panel style reference in crisp black-and-white ink with "
            "clean panel-ready linework and expressive character proportions, no text or speech "
            "bubbles."
        ),
        "webtoon": (
            "Korean webtoon / manhwa interior panel style reference in vibrant cel-shaded digital "
            "color, clean crisp lineart, vertical-scroll aesthetic, no text or speech bubbles."
        ),
        "comic": (
            "Western graphic novel interior panel style reference in editorial ink and full color, "
            "clean print-ready composition, no text or speech bubbles."
        ),
        "picture_book": (
            "Children's picture book style reference, warm full-color illustration with soft "
            "painterly textures, friendly rounded shapes, gentle lighting, no text."
        ),
    }
    base = base_by_kind.get(kind, "Clean editorial illustration style reference, no text.")
    parts = [base, detail_level_prompt(kind, level)]
    if has_references:
        parts.append(ANCHOR_REFERENCE_NOTE)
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
