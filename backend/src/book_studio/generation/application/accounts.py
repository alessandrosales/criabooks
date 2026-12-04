"""Provider accounts: the ChatGPT plan login (codex, ADR-0016)."""

from __future__ import annotations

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
    if _codex is None:
        return []
    ready = codex_connected()
    return [
        ProviderStatus(
            "codex",
            "ChatGPT (sua assinatura)",
            True,
            True,
            ready,
            "Conectado" if ready else "Conecte sua conta ChatGPT",
        )
    ]
