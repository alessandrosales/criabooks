"""ChatGPT Plus / Codex provider using the ChatGPT subscription plan."""

from __future__ import annotations

import base64

from PIL import Image

from book_studio.generation.domain.image_provider import (
    CharacterReference,
    ImageProvider,
    ProviderError,
    character_reference_note,
    continuity_note,
    edit_source_note,
    extra_style_note,
    pick_size,
    pose_guide_note,
    register,
    style_reference_note,
)
from book_studio.generation.infrastructure.codex_auth import (
    DEFAULT_CODEX_MODEL,
    CodexAuthError,
    create_image,
    normalize_codex_model,
)

_SIZES: dict[str, tuple[int, int]] = {
    "square": (1024, 1024),
    "portrait": (1024, 1536),
    "landscape": (1536, 1024),
}


@register("codex")
class CodexProvider(ImageProvider):
    name = "codex"
    default_model = DEFAULT_CODEX_MODEL
    sizes = _SIZES

    def generate(
        self,
        prompt: str,
        *,
        negative_prompt: str = "",
        target_size: tuple[int, int] = (1024, 1024),
        seed: int | None = None,
        references: list[CharacterReference] | None = None,
        style_reference: bytes | None = None,
        edit_source: bytes | None = None,
        extra_style: list[bytes] | None = None,
        keep_colors: bool = False,
        continuity: list[bytes] | None = None,
        pose_guide: bytes | None = None,
    ) -> Image.Image:
        model = normalize_codex_model(self.model)
        if negative_prompt:
            prompt = f"{prompt}\n\nAvoid: {negative_prompt}"
        image_urls: list[str] = []
        if edit_source is not None:
            prompt = f"{prompt}\n\n{edit_source_note()}"
            image_urls.append(
                "data:image/png;base64," + base64.b64encode(edit_source).decode("ascii")
            )
        elif style_reference is not None:
            prompt = f"{prompt}\n\n{style_reference_note()}"
            image_urls.append(
                "data:image/png;base64," + base64.b64encode(style_reference).decode("ascii")
            )
        if extra_style and style_reference is not None and edit_source is None:
            prompt = f"{prompt}\n\n{extra_style_note(len(extra_style))}"
            image_urls.extend(
                "data:image/png;base64," + base64.b64encode(data).decode("ascii")
                for data in extra_style
            )
        if references:
            note = character_reference_note(
                [name for name, _data in references],
                after_style=bool(image_urls),
                keep_colors=keep_colors,
            )
            prompt = f"{prompt}\n\n{note}"
            image_urls.extend(
                "data:image/png;base64," + base64.b64encode(data).decode("ascii")
                for _name, data in references
            )
        if pose_guide is not None:
            prompt = f"{prompt}\n\n{pose_guide_note()}"
            image_urls.append(
                "data:image/png;base64," + base64.b64encode(pose_guide).decode("ascii")
            )
        if continuity:
            prompt = f"{prompt}\n\n{continuity_note(len(continuity))}"
            image_urls.extend(
                "data:image/png;base64," + base64.b64encode(data).decode("ascii")
                for data in continuity
            )
        w, h = pick_size(target_size, _SIZES)
        try:
            data = create_image(prompt, image_urls=image_urls or None, model=model, size=f"{w}x{h}")
        except CodexAuthError as exc:
            raise ProviderError(str(exc)) from exc
        return self._from_bytes(data)
