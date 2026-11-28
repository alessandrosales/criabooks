"""Livro-jogo / escape Kind (``gamebook``), composed by the prose studio."""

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


class GamebookBriefing(ProseBookBriefing):
    premise: str = Field(
        min_length=3,
        max_length=2000,
        title="Premissa da aventura",
        description=(
            "O desafio do leitor em poucas linhas. "
            "Personagens, regras do jogo e mapa de seções ficam no guia."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    genre: BookGenre = Field(
        default=BookGenre.FICTION,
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
    chapter_count: int = Field(default=40, ge=1, le=200, title="Quantidade de seções")
    audience: str = Field(default="jovens", min_length=3, title="Público")


class GamebookKind:
    descriptor = KindDescriptor(
        key="gamebook",
        label="Livro-jogo / escape",
        description="Aventura em seções numeradas com escolhas, enigmas e finais diferentes.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL, GeneratorSource.UPLOAD),
    )
    briefing_schema = GamebookBriefing
    settings_schema = ProseBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
