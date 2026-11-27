"""Background device-code login for the ChatGPT plan (ported from v1 ``web/auth_flow.py``)."""

from __future__ import annotations

import threading

from book_studio.generation.application.accounts import CodexStatus
from book_studio.generation.infrastructure import codex_auth


class CodexLogin:
    """Implements ``generation.application.accounts.CodexAccount``."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending = False
        self._user_code: str | None = None
        self._url = codex_auth.DEVICE_LOGIN_URL
        self._error: str | None = None

    def connected(self) -> bool:
        return codex_auth.is_authenticated()

    def status(self) -> CodexStatus:
        with self._lock:
            return CodexStatus(
                connected=codex_auth.is_authenticated(),
                pending=self._pending,
                user_code=self._user_code,
                verification_url=self._url,
                error=self._error,
            )

    def start(self) -> CodexStatus:
        with self._lock:
            if codex_auth.is_authenticated() or self._pending:
                pass
            else:
                self._pending = True
                self._user_code = None
                self._error = None
                threading.Thread(target=self._run, daemon=True).start()
        return self.status()

    def _run(self) -> None:
        try:
            # The browser is opened by the user from the UI, never by the server.
            codex_auth.authenticate(on_code=self._on_code, open_browser=lambda _url: False)
            error = None
        except Exception as exc:  # surfaced to the UI
            error = str(exc)
        with self._lock:
            self._pending = False
            self._error = error

    def _on_code(self, user_code: str, url: str) -> None:
        with self._lock:
            self._user_code = user_code
            self._url = url

    def logout(self) -> CodexStatus:
        codex_auth.clear_tokens()
        with self._lock:
            self._pending = False
            self._user_code = None
            self._error = None
        return self.status()

    def models(self) -> list[str]:
        try:
            return codex_auth.available_models()
        except codex_auth.CodexAuthError:
            return []
