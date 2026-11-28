"""Apostila / workbook Kind (``workbook``), composed by the prose studio."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)
from book_studio.kinds.plugins.prose_book.kind import (
    BookGenre,
    ProseBookBriefing,
    ProseBookSettings,
)


class WorkbookBriefing(ProseBookBriefing):
    premise: str = Field(
        min_length=3,
        max_length=2000,
        title="Assunto da apostila",
        description=(
            "O que o leitor vai aprender e em que nível. Lições, regras e exercícios ficam no guia."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    genre: BookGenre = Field(
        default=BookGenre.TECHNICAL,
        title="Gênero",
        json_schema_extra={
            "x-enum-labels": {
                "fiction": "Ficção",
                "nonfiction": "Não ficção",
                "technical": "Técnico / didático",
                "biography": "Biografia",
                "poetry": "Poesia",
            }
        },
    )
    chapter_count: int = Field(default=12, ge=1, le=200, title="Quantidade de lições")
    audience: str = Field(default="estudantes", min_length=3, title="Público")


class WorkbookKind:
    descriptor = KindDescriptor(
        key="workbook",
        label="Apostila / workbook",
        description=(
            "Lições com explicação, exemplos e exercícios ao fim de cada unidade, com gabarito."
        ),
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL, GeneratorSource.UPLOAD),
    )
    briefing_schema = WorkbookBriefing
    settings_schema = ProseBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
