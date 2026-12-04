"""Text LLM adapters (ported from v1 ``story.py``): ChatGPT plan (codex), OpenAI, Gemini.

Fallback order when no provider is forced: authenticated codex -> OpenAI -> Gemini.
"""

from __future__ import annotations

import base64
import os
from collections.abc import Sequence
from typing import Any

from book_studio.generation.application.handlers import check_cancelled, current_cancel_token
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


def _openai(instructions: str, user_prompt: str, model: str | None, images: Sequence[bytes]) -> str:
    try:
        from openai import OpenAI
    except ImportError as exc:  # pragma: no cover
        raise LLMError("extra openai não instalado: uv sync --extra openai") from exc
    text_model = (
        model
        if model and not any(k in model.lower() for k in ("image", "dall-e", "flux"))
        else "gpt-4o-mini"
    )
    user: Any = user_prompt
    if images:
        user = [
            {"type": "text", "text": user_prompt},
            *({"type": "image_url", "image_url": {"url": _data_url(image)}} for image in images),
        ]
    messages: Any = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": user},
    ]
    check_cancelled()
    client = OpenAI()
    token = current_cancel_token()
    unregister = token.on_cancel(client.close) if token is not None else (lambda: None)
    try:
        resp = client.chat.completions.create(
            model=text_model,
            response_format={"type": "json_object"},
            messages=messages,
        )
    except Exception as exc:  # pragma: no cover - network
        check_cancelled()
        raise LLMError(f"falha no OpenAI: {exc}") from exc
    finally:
        unregister()
        client.close()
    content = resp.choices[0].message.content if resp.choices else None
    if not isinstance(content, str) or not content:
        raise LLMError("OpenAI retornou resposta vazia")
    return content


def _gemini(instructions: str, user_prompt: str, images: Sequence[bytes]) -> str:
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:  # pragma: no cover
        raise LLMError("extra gemini não instalado: uv sync --extra gemini") from exc
    parts: Any = [f"{instructions}\n\n{user_prompt}"]
    parts.extend(types.Part.from_bytes(data=image, mime_type="image/png") for image in images)
    try:
        resp = genai.Client().models.generate_content(model="gemini-2.5-flash", contents=parts)
    except Exception as exc:  # pragma: no cover - network
        raise LLMError(f"falha no Gemini: {exc}") from exc
    text = getattr(resp, "text", None)
    if not isinstance(text, str) or not text.strip():
        raise LLMError("Gemini retornou resposta vazia")
    return text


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
        wanted = provider.strip().lower()
        if wanted == "codex" and self._codex_ready():
            return _codex(instructions, user_prompt, model, images)
        if wanted == "openai" and os.getenv("OPENAI_API_KEY"):
            return _openai(instructions, user_prompt, model, images)
        if wanted == "gemini" and os.getenv("GEMINI_API_KEY"):
            return _gemini(instructions, user_prompt, images)
        if self._codex_ready():
            return _codex(instructions, user_prompt, model, images)
        if os.getenv("OPENAI_API_KEY"):
            return _openai(instructions, user_prompt, None, images)
        if os.getenv("GEMINI_API_KEY"):
            return _gemini(instructions, user_prompt, images)
        raise LLMError(
            "Nenhum provedor de texto disponível. Conecte sua conta ChatGPT em Configurações "
            "ou defina OPENAI_API_KEY / GEMINI_API_KEY."
        )

    def available(self) -> list[str]:
        out = []
        if self._codex_ready():
            out.append("codex")
        if os.getenv("OPENAI_API_KEY"):
            out.append("openai")
        if os.getenv("GEMINI_API_KEY"):
            out.append("gemini")
        return out
