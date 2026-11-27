"""Error kinds every context raises; the API layer maps them to HTTP statuses."""

from collections.abc import Sequence
from dataclasses import dataclass, field


class DomainError(Exception):
    """Base class. ``message`` is safe to show to the user."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


@dataclass(frozen=True, slots=True)
class Issue:
    code: str
    message: str
    path: tuple[str | int, ...] = field(default_factory=tuple)
    severity: str = "error"


class InvalidInputError(DomainError):
    def __init__(self, message: str, issues: Sequence[Issue] = ()) -> None:
        super().__init__(message)
        self.issues = list(issues)
