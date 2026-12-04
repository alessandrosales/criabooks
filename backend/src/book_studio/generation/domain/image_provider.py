"""Image provider abstraction and registry (ported from v1 ``providers/base.py``).

Adapters in ``infrastructure/providers`` register themselves on import; the composition
root imports them. Pure: depends on Pillow only.
"""

from __future__ import annotations

import io
import math
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from typing import Any

from PIL import Image

CharacterReference = tuple[str, bytes]


class ProviderError(RuntimeError):
    pass


def style_reference_note() -> str:
    """How the model must read the book's style anchor (the first reference image)."""
    return (
        "The FIRST reference image is this book's STYLE ANCHOR: match its drawing style, line "
        "weight, level of detail, white space and composition rhythm. It is a style guide "
        "only: do not copy its scene, objects, characters or text."
    )


def extra_style_note(count: int) -> str:
    """How the model must read additional style samples that follow the first image."""
    return (
        f"The next {count} reference image(s) are ADDITIONAL STYLE SAMPLES chosen for this "
        "book: follow the same rules as the first one (style, line weight, detail and page "
        "format only; never copy their scenes, characters, objects or text)."
    )


def edit_source_note() -> str:
    """How the model must read the page being edited (the first reference image)."""
    return (
        "The FIRST reference image is the CURRENT PAGE being edited. Reproduce it faithfully: "
        "same composition, framing, characters, poses, background, line style and line weight. "
        "Apply ONLY the requested change and leave every other part of the drawing untouched."
    )


def character_reference_note(
    names: list[str], *, after_style: bool, keep_colors: bool = False
) -> str:
    """How the model must read the character model sheets that follow."""
    position = "The next" if after_style else "The"
    listing = "; ".join(f"image {i}: {name}" for i, name in enumerate(names, start=1))
    head = (
        f"{position} {len(names)} reference image(s) are the OFFICIAL CHARACTER MODEL SHEETS "
        f"of this book, in this order ({listing}). Draw each of these characters exactly as "
        "on its sheet: same species, face, proportions, hairstyle, outfit details and "
        "signature prop. Pose and expression follow the scene. "
    )
    if keep_colors:
        return head + (
            "Keep each character's outfit EXACTLY as on the sheet: same garment colors, "
            "stripes, shirt number, socks, glasses and accessories; never swap outfits "
            "between characters. Ignore only the sheet's frame, parchment, labels, text, "
            "extra views and lighting: draw just the characters in the scene, in the art "
            "style requested above."
        )
    return head + (
        "Any colors or photo lighting in a reference are ignored: render in the requested "
        "line-art style."
    )


def pose_guide_note() -> str:
    """How the model must read the pose guide (the reference with plain mannequins)."""
    return (
        "One reference image is a POSE GUIDE: plain colored mannequins on white. Place each "
        "character where its mannequin is, at that size, with the same body pose and facing the "
        "same way. Take ONLY position and pose from it: face, body proportions, clothes and "
        "colors come from the model sheets. Never draw the mannequins or their colors."
    )


def continuity_note(count: int) -> str:
    """How the model must read the approved scenes (always the last reference images)."""
    return (
        f"The LAST {count} reference image(s) are scenes ALREADY APPROVED in this book, for "
        "CONTINUITY: keep the recurring characters' face, hair, proportions and outfit, and the "
        "recurring objects, as drawn there; when the new scene happens in the same place, keep "
        "the setting and light too. If they disagree with a model sheet, the sheet wins. Do not "
        "copy their composition, poses, framing or lettering."
    )


class ImageProvider(ABC):
    """A backend capable of producing a single line-art image."""

    name: str = "base"
    default_model: str = ""
    # True only when the backend really applies ``seed``; otherwise it must not be recorded.
    supports_seed: bool = False
    # Canvas sizes the backend can draw; None when it follows any ``target_size``.
    sizes: Mapping[str, tuple[int, int]] | None = None

    def __init__(self, model: str | None = None) -> None:
        self.model = model or self.default_model

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        negative_prompt: str = "",
        target_size: tuple[int, int] = (2048, 2048),
        seed: int | None = None,
        references: list[CharacterReference] | None = None,
        style_reference: bytes | None = None,
        edit_source: bytes | None = None,
        extra_style: list[bytes] | None = None,
        keep_colors: bool = False,
        continuity: list[bytes] | None = None,
        pose_guide: bytes | None = None,
    ) -> Image.Image:
        """Return a PIL image for the prompt, optionally guided by references.

        ``edit_source`` is an existing image to modify; when given, it replaces the style
        reference as the first image (it already carries the book's style). ``extra_style``
        are more style samples sent right after the style reference. ``keep_colors`` tells the
        model to keep the character sheets' outfit colors (color books) instead of line-art.
        ``continuity`` are approved scenes of the same book, sent last, after the ``pose_guide`` mannequins."""

    @staticmethod
    def _from_bytes(data: bytes) -> Image.Image:
        img = Image.open(io.BytesIO(data))
        img.load()
        return img.convert("RGB")


_REGISTRY: dict[str, Callable[..., ImageProvider]] = {}


def register(name: str) -> Callable[[Callable[..., ImageProvider]], Callable[..., ImageProvider]]:
    def deco(factory: Callable[..., ImageProvider]) -> Callable[..., ImageProvider]:
        _REGISTRY[name] = factory
        return factory

    return deco


def available_providers() -> list[str]:
    return sorted(_REGISTRY)


def get_provider(name: str, model: str | None = None) -> ImageProvider:
    key = name.lower().strip()
    if key not in _REGISTRY:
        raise ProviderError(
            f"unknown provider {name!r}; available: {', '.join(available_providers())}"
        )
    return _REGISTRY[key](model=model)


def aspect_of(target: tuple[int, int]) -> float:
    w, h = target
    return w / h


def pick_size(target: tuple[int, int], options: Mapping[str, tuple[int, int]]) -> tuple[int, int]:
    """Pick the supported size whose aspect ratio best matches the target."""
    want = aspect_of(target)
    return min(options.values(), key=lambda s: abs(aspect_of(s) - want))


# Largest accepted gap between the generated and the page aspect ratio (log scale, about 25%).
ASPECT_TOLERANCE = 0.22


def canvas_for(provider: ImageProvider, target: tuple[int, int]) -> tuple[int, int]:
    """Canvas the provider will really draw on for ``target``."""
    return pick_size(target, provider.sizes) if provider.sizes else target


def orientation_hint(target: tuple[int, int], *, strong: bool = False) -> str:
    """Prompt line that pins the canvas orientation, whatever the reference images look like."""
    w, h = target
    ratio = w / h
    if ratio < 0.92:
        shape = "PORTRAIT (vertical, clearly taller than wide)"
    elif ratio > 1.08:
        shape = "LANDSCAPE (horizontal, clearly wider than tall)"
    else:
        shape = "SQUARE"
    hint = (
        f"Canvas format: {shape}, width to height ratio about {ratio:.2f}. Compose the whole "
        "scene for this exact frame so the artwork fills it edge to edge with no empty bands, "
        "whatever the aspect ratio of any reference image."
    )
    if strong:
        hint = f"IMPORTANT: the previous attempt had the wrong orientation. {hint}"
    return hint


def crop_hint(canvas: tuple[int, int], target: tuple[int, int]) -> str:
    """Prompt line that keeps what matters inside the part of ``canvas`` that survives the crop."""
    have, want = aspect_of(canvas), aspect_of(target)
    edges = "top and bottom" if want > have else "left and right"
    cut = math.ceil((1 - min(have, want) / max(have, want)) * 50)
    return (
        f"CROP: the {edges} edges will be trimmed, about {cut}% of the canvas on each side. Keep "
        "faces, hands, the main action and ALL lettering (balloons, captions, sound effects) "
        "fully inside the central area; only background may reach the trimmed edges."
    )


def aspect_mismatch(
    img: Image.Image, target: tuple[int, int], tolerance: float = ASPECT_TOLERANCE
) -> bool:
    got = img.width / img.height
    want = target[0] / target[1]
    return abs(math.log(got / want)) > tolerance


def generate_matching(
    provider: ImageProvider,
    prompt: str,
    *,
    target_size: tuple[int, int],
    attempts: int = 3,
    **kwargs: Any,
) -> Image.Image:
    """Generate an image and retry when its orientation does not match the page.

    A page wider or taller than every canvas of the provider can never match: there the closest
    canvas is accepted and the prompt says which edges will be cropped.
    """
    canvas = canvas_for(provider, target_size)
    cropped = abs(math.log(aspect_of(canvas) / aspect_of(target_size))) > ASPECT_TOLERANCE
    expected = canvas if cropped else target_size
    seed = kwargs.get("seed")
    last: Image.Image | None = None
    for attempt in range(max(1, attempts)):
        if seed is not None:
            kwargs["seed"] = seed + attempt
        hint = orientation_hint(expected, strong=attempt > 0)
        if cropped:
            hint = f"{hint}\n\n{crop_hint(canvas, target_size)}"
        img = provider.generate(f"{prompt}\n\n{hint}", target_size=target_size, **kwargs)
        last = img
        if not (aspect_mismatch(img, expected) and aspect_mismatch(img, target_size)):
            return img
    assert last is not None
    return last
