"""Word search Kind (ADR-0022). Generator and solver land in phase 3."""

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


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class WordSearchBriefing(BaseModel):
    themes: list[str] = Field(
        min_length=1, title="Temas", description="Um tema por linha. Ex.: frutas, profissões."
    )
    audience: str = Field(default="adultos", min_length=3, title="Público")
    puzzle_count: int = Field(default=50, ge=1, le=500, title="Quantidade de puzzles")
    difficulty: Difficulty = Field(
        default=Difficulty.MEDIUM,
        title="Dificuldade",
        json_schema_extra={
            "x-enum-labels": {"easy": "Fácil", "medium": "Médio", "hard": "Difícil"}
        },
    )


class _WordSearchSettingsBase(BaseModel):
    grid_size: int = Field(default=15, ge=8, le=30, title="Tamanho da grade")
    strip_accents: bool = Field(default=True, title="Remover acentos")
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class WordSearchSettings(BookMatterSettings, _WordSearchSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class WordSearchKind:
    descriptor = KindDescriptor(
        key="word_search",
        label="Caça-palavras",
        description="Grades procedurais com listas temáticas e gabarito.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = WordSearchBriefing
    settings_schema = WordSearchSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        assert isinstance(briefing, WordSearchBriefing)
        if any(not t.strip() for t in briefing.themes):
            return [ValidationIssue(code="empty_theme", message="Há um tema vazio.")]
        return []
