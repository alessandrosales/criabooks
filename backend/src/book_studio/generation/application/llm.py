"""Text LLM entry point for every context (plugins included).

The adapter is installed by the composition root (``bootstrap``), so callers depend
on this module only, never on ``generation.infrastructure``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from typing import Any, Protocol


class LLMError(RuntimeError):
    """Provider unavailable, request failed or the answer was unusable. Safe to show."""


class TextLLM(Protocol):
    def __call__(
        self,
        instructions: str,
        user_prompt: str,
        *,
        provider: str = "",
        model: str | None = None,
        image: bytes | None = None,
        references: Sequence[bytes] = (),
    ) -> str: ...

    def available(self) -> list[str]: ...


_backend: TextLLM | None = None


def configure(backend: TextLLM) -> None:
    global _backend
    _backend = backend


def call_text_llm(
    instructions: str,
    user_prompt: str,
    *,
    provider: str = "",
    model: str | None = None,
    image: bytes | None = None,
    references: Sequence[bytes] = (),
) -> str:
    """``references`` are images sent after ``image``, for the model to compare it with."""
    if _backend is None:
        raise LLMError("Nenhum provedor de texto configurado")
    return _backend(
        instructions,
        user_prompt,
        provider=provider,
        model=model,
        image=image,
        references=references,
    )


def available_text_providers() -> list[str]:
    return _backend.available() if _backend is not None else []


def extract_json_object(raw: str) -> dict[str, Any]:
    """Pulls the JSON object out of an LLM answer (bare, fenced or wrapped in prose)."""
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    else:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            text = text[start : end + 1]
    try:
        # Models often put raw line breaks inside multi-paragraph strings: accept them.
        parsed = json.loads(text, strict=False)
    except json.JSONDecodeError as exc:
        raise LLMError("A resposta do modelo não veio em JSON válido. Tente de novo.") from exc
    if not isinstance(parsed, dict):
        raise LLMError("Resposta estruturada inválida")
    return parsed
