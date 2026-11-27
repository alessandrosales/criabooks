"""Maps domain errors to HTTP responses with a stable JSON shape."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from book_studio.shared.errors import ConflictError, DomainError, InvalidInputError, NotFoundError


class IssueOut(BaseModel):
    code: str
    message: str
    path: list[str | int]
    severity: str


class ErrorOut(BaseModel):
    error: str
    message: str
    issues: list[IssueOut] = []


def _response(status: int, error: str, exc: DomainError) -> JSONResponse:
    issues = exc.issues if isinstance(exc, InvalidInputError) else []
    body = ErrorOut(
        error=error,
        message=exc.message,
        issues=[
            IssueOut(code=i.code, message=i.message, path=list(i.path), severity=i.severity)
            for i in issues
        ],
    )
    return JSONResponse(status_code=status, content=body.model_dump())


async def _domain_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    if isinstance(exc, NotFoundError):
        return _response(404, "not_found", exc)
    if isinstance(exc, ConflictError):
        return _response(409, "conflict", exc)
    if isinstance(exc, InvalidInputError):
        return _response(422, "invalid_input", exc)
    return _response(400, "domain_error", exc)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, _domain_error)


ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    404: {"model": ErrorOut},
    409: {"model": ErrorOut},
    422: {"model": ErrorOut},
}
