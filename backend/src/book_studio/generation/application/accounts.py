"""Provider accounts: the ChatGPT plan login (codex) and API-key presence (ADR-0016)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class CodexStatus:
    connected: bool
    pending: bool
    user_code: str | None
    verification_url: str
    error: str | None


class CodexAccount(Protocol):
    def connected(self) -> bool: ...

    def status(self) -> CodexStatus: ...

    def start(self) -> CodexStatus: ...

    def logout(self) -> CodexStatus: ...

    def models(self) -> list[str]: ...


_codex: CodexAccount | None = None


def configure(account: CodexAccount | None) -> None:
    """``None`` disables the personal-only provider (SaaS mode)."""
    global _codex
    _codex = account


def codex_account() -> CodexAccount | None:
    return _codex


def codex_connected() -> bool:
    return _codex is not None and _codex.connected()


@dataclass(frozen=True, slots=True)
class ProviderStatus:
    name: str
    label: str
    image: bool
    text: bool
    ready: bool
    detail: str


def provider_statuses() -> list[ProviderStatus]:
    codex_on = _codex is not None
    out = []
    if codex_on:
        ready = codex_connected()
        out.append(
            ProviderStatus(
                "codex",
                "ChatGPT (sua assinatura)",
                True,
                True,
                ready,
                "Conectado" if ready else "Conecte sua conta ChatGPT",
            )
        )
    for name, label, env in (
        ("openai", "OpenAI (API)", "OPENAI_API_KEY"),
        ("gemini", "Google Gemini (API)", "GEMINI_API_KEY"),
    ):
        ready = bool(os.getenv(env))
        out.append(
            ProviderStatus(
                name, label, True, True, ready, "Chave configurada" if ready else f"Defina {env}"
            )
        )
    return out
