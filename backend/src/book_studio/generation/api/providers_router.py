"""Provider accounts for the settings screen (ChatGPT plan login, API keys)."""

from dataclasses import asdict

from fastapi import APIRouter
from pydantic import BaseModel

from book_studio.generation.application import accounts
from book_studio.shared.errors import NotFoundError
from book_studio.web.errors import ERROR_RESPONSES

router = APIRouter(prefix="/providers", tags=["providers"], responses=ERROR_RESPONSES)


class ProviderOut(BaseModel):
    name: str
    label: str
    image: bool
    text: bool
    ready: bool
    detail: str


class CodexOut(BaseModel):
    enabled: bool
    connected: bool
    pending: bool
    user_code: str | None
    verification_url: str | None
    error: str | None


def _codex_out() -> CodexOut:
    account = accounts.codex_account()
    if account is None:
        return CodexOut(
            enabled=False,
            connected=False,
            pending=False,
            user_code=None,
            verification_url=None,
            error=None,
        )
    st = account.status()
    return CodexOut(
        enabled=True,
        connected=st.connected,
        pending=st.pending,
        user_code=st.user_code,
        verification_url=st.verification_url,
        error=st.error,
    )


def _account() -> accounts.CodexAccount:
    account = accounts.codex_account()
    if account is None:
        raise NotFoundError("O provedor ChatGPT está desativado nesta instalação")
    return account


@router.get("", response_model=list[ProviderOut], operation_id="listProviders")
def list_providers() -> list[ProviderOut]:
    return [ProviderOut(**asdict(s)) for s in accounts.provider_statuses()]


@router.get("/codex", response_model=CodexOut, operation_id="getCodexStatus")
def codex_status() -> CodexOut:
    return _codex_out()


@router.post("/codex/login", response_model=CodexOut, operation_id="startCodexLogin")
def codex_login() -> CodexOut:
    _account().start()
    return _codex_out()


@router.post("/codex/logout", response_model=CodexOut, operation_id="logoutCodex")
def codex_logout() -> CodexOut:
    _account().logout()
    return _codex_out()


@router.get("/codex/models", response_model=list[str], operation_id="listCodexModels")
def codex_models() -> list[str]:
    return _account().models()
