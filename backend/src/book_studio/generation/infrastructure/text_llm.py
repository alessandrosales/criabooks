"""Text LLM adapter: the ChatGPT plan (codex)."""

from __future__ import annotations

import base64
from collections.abc import Sequence

from book_studio.generation.application.llm import LLMError
from book_studio.generation.infrastructure import codex_auth


def _data_url(image: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(image).decode("ascii")


def _codex(instructions: str, user_prompt: str, model: str | None, images: Sequence[bytes]) -> str:
    resolved = codex_auth.resolve_codex_model(model)
    content: list[dict[str, str]] = [{"type": "input_text", "text": user_prompt}]
    content.extend({"type": "input_image", "image_url": _data_url(image)} for image in images)
    try:
        return codex_auth.create_response(
            model=resolved, instructions=instructions, content=content
        )
    except codex_auth.CodexAuthError as exc:
        raise LLMError(str(exc)) from exc


class DefaultTextLLM:
    """Implements ``generation.application.llm.TextLLM``."""

    def __init__(self, enable_codex: bool = True) -> None:
        self._enable_codex = enable_codex

    def _codex_ready(self) -> bool:
        return self._enable_codex and codex_auth.is_authenticated()

    def __call__(
        self,
        instructions: str,
        user_prompt: str,
        *,
        provider: str = "",
        model: str | None = None,
        image: bytes | None = None,
        references: Sequence[bytes] = (),
    ) -> str:
        images = [*([image] if image is not None else []), *references]
        if self._codex_ready():
            return _codex(instructions, user_prompt, model, images)
        raise LLMError(
            "Nenhum provedor de texto disponível. Conecte sua conta ChatGPT em Configurações."
        )

    def available(self) -> list[str]:
        return ["codex"] if self._codex_ready() else []
