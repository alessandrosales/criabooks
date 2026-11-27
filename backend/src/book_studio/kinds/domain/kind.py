"""Publication Kind plugin contract (ADR-0003, ADR-0013).

A Kind tells the core which pipeline stages a publication uses, which briefing and
settings it accepts, how its content units are generated and how they are validated.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel

from book_studio.shared.provenance import GeneratorSource

__all__ = [
    "NO_IDENTITY_STAGES",
    "GeneratorSource",
    "KindDescriptor",
    "PublicationKind",
    "Stage",
    "ValidationIssue",
]


class Stage(StrEnum):
    BRIEFING = "briefing"
    IDENTITY = "identity"
    OUTLINE = "outline"
    PAGES = "pages"
    COVER = "cover"
    REVIEW = "review"
    EXPORT = "export"


@dataclass(frozen=True, slots=True)
class KindDescriptor:
    key: str
    label: str
    description: str
    stages: tuple[Stage, ...]
    sources: tuple[GeneratorSource, ...]


class ValidationIssue(BaseModel):
    code: str
    message: str
    severity: str = "error"
    page_ref: str | None = None


# Stages for kinds without a visual identity (no cast, no style anchor), e.g. puzzles.
NO_IDENTITY_STAGES: tuple[Stage, ...] = tuple(s for s in Stage if s is not Stage.IDENTITY)


class PublicationKind(Protocol):
    # Read-only members so plugins can narrow them to their own schema classes.
    @property
    def descriptor(self) -> KindDescriptor: ...

    @property
    def briefing_schema(self) -> type[BaseModel]: ...

    @property
    def settings_schema(self) -> type[BaseModel]: ...

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]: ...
