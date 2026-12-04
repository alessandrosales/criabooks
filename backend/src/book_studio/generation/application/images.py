"""Image generation entry point: resolves a provider by name (adapters register on import)."""

from __future__ import annotations

import os

from book_studio.generation.domain.image_provider import (
    ImageProvider,
    ProviderError,
    available_providers,
    canvas_for,
    generate_matching,
    get_provider,
)

__all__ = [
    "ImageProvider",
    "ProviderError",
    "available_providers",
    "canvas_for",
    "default_image_provider",
    "generate_matching",
    "get_provider",
    "provider_ready",
]


def provider_ready(name: str) -> bool:
    if name == "codex":
        from book_studio.generation.application.accounts import codex_connected

        return codex_connected()
    if name == "openai":
        return bool(os.getenv("OPENAI_API_KEY"))
    if name == "gemini":
        return bool(os.getenv("GEMINI_API_KEY"))
    return name in available_providers()


def default_image_provider() -> tuple[str, str | None]:
    """Same preference as v1: connected ChatGPT plan first, then API keys."""
    for name in ("codex", "openai", "gemini"):
        if name in available_providers() and provider_ready(name):
            return name, None
    raise ProviderError(
        "Nenhum provedor de imagem disponível. Conecte sua conta ChatGPT em Configurações "
        "ou defina OPENAI_API_KEY / GEMINI_API_KEY."
    )
