"""Crossword Kind, Brazilian "cruzadas diretas" first (ADR-0021)."""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)
from book_studio.kinds.domain.matter_settings import BookMatterSettings


class CrosswordStyle(StrEnum):
    ARROW = "arrow"  # cruzadas diretas: clues inside cells
    NUMBERED = "numbered"  # American/British grid, later variant


class CrosswordBriefing(BaseModel):
    themes: list[str] = Field(min_length=1, title="Temas", description="Um tema por linha.")
    audience: str = Field(default="adultos", min_length=3, title="Público")
    puzzle_count: int = Field(default=40, ge=1, le=300, title="Quantidade de puzzles")


class _CrosswordSettingsBase(BaseModel):
    style: CrosswordStyle = Field(
        default=CrosswordStyle.ARROW,
        title="Estilo",
        json_schema_extra={
            "x-enum-labels": {"arrow": "Cruzadas diretas", "numbered": "Grade numerada"}
        },
    )
    rows: int = Field(default=13, ge=5, le=25, title="Linhas")
    cols: int = Field(default=11, ge=5, le=25, title="Colunas")
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class CrosswordSettings(BookMatterSettings, _CrosswordSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class CrosswordKind:
    descriptor = KindDescriptor(
        key="crossword",
        label="Palavras cruzadas",
        description="Cruzadas diretas com grade procedural e pistas por LLM validadas.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = CrosswordBriefing
    settings_schema = CrosswordSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
