"""Editorial structure: Publication → Section → Page → Block (docs/produto/glossario.md)."""

import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

from book_studio.shared.errors import InvalidInputError
from book_studio.shared.ids import WorkspaceId


class PublicationStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    READY = "ready"
    ARCHIVED = "archived"


class SectionRole(StrEnum):
    COVER = "cover"
    FRONT_MATTER = "front_matter"
    BODY = "body"
    ANSWER_KEY = "answer_key"
    BACK_MATTER = "back_matter"


_BLOCK_TYPE_RE = re.compile(r"^[a-z][a-z0-9_]{1,49}$")
_LANGUAGE_RE = re.compile(r"^[a-z]{2,3}(-[A-Z]{2})?$")


def check_block_type(value: str) -> str:
    if not _BLOCK_TYPE_RE.fullmatch(value):
        raise InvalidInputError(f"Tipo de bloco inválido: {value!r}")
    return value


def check_title(value: str) -> str:
    title = value.strip()
    if not title or len(title) > 200:
        raise InvalidInputError("O título deve ter entre 1 e 200 caracteres")
    return title


def check_language(value: str) -> str:
    if not _LANGUAGE_RE.fullmatch(value):
        raise InvalidInputError(f"Idioma inválido: {value!r} (use, por exemplo, pt-BR)")
    return value


@dataclass(frozen=True, slots=True)
class Publication:
    id: str
    workspace_id: WorkspaceId
    kind: str
    title: str
    language: str
    status: PublicationStatus
    current_stage: str
    briefing: dict[str, Any] | None
    settings: dict[str, Any]
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True, slots=True)
class Section:
    id: str
    publication_id: str
    kind: str
    role: SectionRole
    title: str
    position: int


@dataclass(frozen=True, slots=True)
class Page:
    id: str
    section_id: str
    position: int
    template: str | None = None
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Block:
    id: str
    page_id: str
    type: str
    position: int
    data: dict[str, Any] = field(default_factory=dict)
    asset_id: str | None = None
    revision_id: str | None = None


@dataclass(frozen=True, slots=True)
class PageTree:
    page: Page
    blocks: list[Block]


@dataclass(frozen=True, slots=True)
class SectionTree:
    section: Section
    pages: list[PageTree]


@dataclass(frozen=True, slots=True)
class PublicationTree:
    publication: Publication
    sections: list[SectionTree]
