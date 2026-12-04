"""OpenAI Images provider (gpt-image-1 / dall-e-3)."""

from __future__ import annotations

import base64
import os
from typing import Any

from PIL import Image

from book_studio.generation.application.handlers import check_cancelled, current_cancel_token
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

_SIZES: dict[str, tuple[int, int]] = {
    "square": (1024, 1024),
    "portrait": (1024, 1536),
    "landscape": (1536, 1024),
}


@register("openai")
class OpenAIProvider(ImageProvider):
    name = "openai"
    default_model = "gpt-image-1"
    sizes = _SIZES

    def _client(self) -> Any:
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise ProviderError("openai extra not installed: uv sync --extra openai") from exc
        if not os.getenv("OPENAI_API_KEY"):
            raise ProviderError("OPENAI_API_KEY is not set")
        return OpenAI()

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
        w, h = pick_size(target_size, _SIZES)
        size = f"{w}x{h}"
        full_prompt = prompt if not negative_prompt else f"{prompt}\n\nAvoid: {negative_prompt}"
        check_cancelled()
        client = self._client()
        token = current_cancel_token()
        unregister = token.on_cancel(client.close) if token is not None else (lambda: None)
        try:
            if (
                references
                or continuity
                or pose_guide is not None
                or style_reference is not None
                or edit_source is not None
            ):
                if self.model != "gpt-image-1":
                    raise ProviderError(
                        "reference images require model gpt-image-1 for the openai provider"
                    )
                files: list[tuple[str, bytes, str]] = []
                if edit_source is not None:
                    full_prompt = f"{full_prompt}\n\n{edit_source_note()}"
                    files.append(("page.png", edit_source, "image/png"))
                elif style_reference is not None:
                    full_prompt = f"{full_prompt}\n\n{style_reference_note()}"
                    files.append(("style.png", style_reference, "image/png"))
                if extra_style and style_reference is not None and edit_source is None:
                    full_prompt = f"{full_prompt}\n\n{extra_style_note(len(extra_style))}"
                    files.extend(
                        (f"style-{i}.png", data, "image/png")
                        for i, data in enumerate(extra_style, 2)
                    )
                if references:
                    note = character_reference_note(
                        [name for name, _data in references],
                        after_style=bool(files),
                        keep_colors=keep_colors,
                    )
                    full_prompt = f"{full_prompt}\n\n{note}"
                    files.extend((f"{name}.png", data, "image/png") for name, data in references)
                if pose_guide is not None:
                    full_prompt = f"{full_prompt}\n\n{pose_guide_note()}"
                    files.append(("pose.png", pose_guide, "image/png"))
                if continuity:
                    full_prompt = f"{full_prompt}\n\n{continuity_note(len(continuity))}"
                    files.extend(
                        (f"scene-{i}.png", data, "image/png")
                        for i, data in enumerate(continuity, 1)
                    )
                try:
                    edit = client.images.edit(
                        model=self.model,
                        image=files,
                        prompt=full_prompt,
                        size=size,
                        n=1,
                    )
                except Exception as exc:  # pragma: no cover - network errors
                    check_cancelled()
                    raise ProviderError(f"openai edit failed: {exc}") from exc
                return self._from_bytes(base64.b64decode(edit.data[0].b64_json))

            kwargs: dict[str, object] = {
                "model": self.model,
                "prompt": full_prompt,
                "size": size,
                "n": 1,
            }
            if self.model == "gpt-image-1":
                kwargs["background"] = "opaque"
                kwargs["quality"] = "high"

            try:
                result = client.images.generate(**kwargs)
            except Exception as exc:  # pragma: no cover - network errors
                check_cancelled()
                raise ProviderError(f"openai generation failed: {exc}") from exc

            item = result.data[0]
            b64 = getattr(item, "b64_json", None)
            if b64:
                return self._from_bytes(base64.b64decode(b64))
            raise ProviderError("openai returned no image data")
        finally:
            unregister()
            client.close()
