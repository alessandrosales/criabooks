"""The AI provider and model every book uses: one choice per workspace, not per book.

Stored in the workspace preferences under ``"ai"``. An empty provider means automatic
(the connected ChatGPT plan first, then the API keys); the model only applies to the
chosen provider (empty = that provider's default).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy.orm import Session

from book_studio.bootstrap import Runtime
from book_studio.generation.application.images import default_image_provider

PREFERENCE_KEY = "ai"
ProviderName = Literal["", "codex", "openai", "gemini"]


@dataclass(frozen=True, slots=True)
class AiChoice:
    provider: str = ""
    model: str | None = None

    def image(self) -> tuple[str, str | None]:
        """Provider and model for images; automatic picks the first available provider."""
        if not self.provider:
            return default_image_provider()
        return self.provider, self.model

    def text(self) -> tuple[str, str | None]:
        """Provider and model for text calls (empty provider = the LLM's own fallback order)."""
        return self.provider, self.model


def ai_choice(runtime: Runtime, session: Session) -> AiChoice:
    """The workspace's choice, read inside the caller's session."""
    raw = runtime.workspace_service(session).preference(PREFERENCE_KEY)
    provider = str(raw.get("provider") or "")
    model = str(raw.get("model") or "").strip()
    return AiChoice(provider, model or None) if provider else AiChoice()
