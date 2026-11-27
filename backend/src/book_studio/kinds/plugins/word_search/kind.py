"""Word search Kind (ADR-0022). Generator and solver land in phase 3."""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    NO_IDENTITY_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)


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


class WordSearchSettings(BaseModel):
    grid_size: int = Field(default=15, ge=8, le=30, title="Tamanho da grade")
    strip_accents: bool = Field(default=True, title="Remover acentos")
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class WordSearchKind:
    descriptor = KindDescriptor(
        key="word_search",
        label="Caça-palavras",
        description="Grades procedurais com listas temáticas e gabarito.",
        stages=NO_IDENTITY_STAGES,
        sources=(GeneratorSource.PROCEDURAL, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = WordSearchBriefing
    settings_schema = WordSearchSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        assert isinstance(briefing, WordSearchBriefing)
        if any(not t.strip() for t in briefing.themes):
            return [ValidationIssue(code="empty_theme", message="Há um tema vazio.")]
        return []
