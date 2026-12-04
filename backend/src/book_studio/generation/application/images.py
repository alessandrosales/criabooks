"""Image generation entry point: resolves a provider by name (adapters register on import)."""

from __future__ import annotations

from book_studio.generation.application.accounts import codex_connected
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
]


def default_image_provider() -> tuple[str, str | None]:
    """The connected ChatGPT plan."""
    if "codex" in available_providers() and codex_connected():
        return "codex", None
    raise ProviderError(
        "Nenhum provedor de imagem disponível. Conecte sua conta ChatGPT em Configurações."
    )
