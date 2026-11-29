"""API of the workspace-wide AI choice (provider and model used by every book)."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from book_studio.generation.application import accounts
from book_studio.studio.ai import PREFERENCE_KEY, ProviderName
from book_studio.web.deps import WorkspaceServiceDep
from book_studio.web.errors import ERROR_RESPONSES

# Image models per provider; the ChatGPT plan list is replaced by the live catalog when known.
_STATIC_MODELS: dict[str, list[str]] = {
    "codex": [
        "gpt-5.4-mini",
        "gpt-5.4",
        "gpt-5.5",
        "gpt-5.6-luna",
        "gpt-5.6-terra",
        "gpt-5.6-sol",
        "gpt-6-luna",
        "gpt-6-sol",
        "gpt-6.1-terra",
        "gpt-6.1-sol",
        "gpt-6.2-astra",
        "gpt-6.2-sol",
    ],
    "openai": ["gpt-image-1", "dall-e-3"],
    "gemini": ["imagen-3.0-generate-002", "imagen-3.0-fast-generate-001"],
}
_DEFAULTS = {"codex": "gpt-5.4-mini", "openai": "gpt-image-1", "gemini": "imagen-3.0-generate-002"}


router = APIRouter(prefix="/ai", tags=["ai"], responses=ERROR_RESPONSES)


class ModelOption(BaseModel):
    value: str
    label: str


class AiProviderOut(BaseModel):
    name: str
    label: str
    ready: bool
    detail: str
    models: list[ModelOption]


class AiSettingsOut(BaseModel):
    provider: str
    model: str
    providers: list[AiProviderOut]


class AiSettingsIn(BaseModel):
    provider: ProviderName = ""
    model: str = Field(default="", max_length=80)


def _models(name: str) -> list[ModelOption]:
    names = _STATIC_MODELS.get(name, [])
    if name == "codex" and (account := accounts.codex_account()) and account.connected():
        names = account.models() or names
    default = _DEFAULTS.get(name, "")
    options = [ModelOption(value="", label=f"Padrão ({default})" if default else "Padrão")]
    return options + [ModelOption(value=m, label=m) for m in names]


def _out(raw: dict[str, object]) -> AiSettingsOut:
    return AiSettingsOut(
        provider=str(raw.get("provider") or ""),
        model=str(raw.get("model") or ""),
        providers=[
            AiProviderOut(
                name=s.name, label=s.label, ready=s.ready, detail=s.detail, models=_models(s.name)
            )
            for s in accounts.provider_statuses()
        ],
    )


@router.get("", response_model=AiSettingsOut, operation_id="getAiSettings")
def get_ai_settings(workspace: WorkspaceServiceDep) -> AiSettingsOut:
    """Provider and model used by every book, with what each provider offers."""
    return _out(workspace.preference(PREFERENCE_KEY))


@router.put("", response_model=AiSettingsOut, operation_id="setAiSettings")
def set_ai_settings(body: AiSettingsIn, workspace: WorkspaceServiceDep) -> AiSettingsOut:
    value = {"provider": body.provider, "model": body.model.strip() if body.provider else ""}
    return _out(workspace.set_preference(PREFERENCE_KEY, value))
