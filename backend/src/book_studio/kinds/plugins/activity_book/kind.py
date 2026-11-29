"""Activity Book Kind (Fase 4, ADR-0020): mixed typed sections in one publication."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)
from book_studio.kinds.domain.matter_settings import BookMatterSettings


class ActivityBookBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Animais", "Natureza", "Viagem"],
        min_length=1,
        title="Temas do livro",
        description="Um tema por linha, usado nas seções de atividades.",
    )
    audience: str = Field(default="crianças", min_length=3, title="Público")
    puzzle_count: int = Field(default=12, ge=2, le=200, title="Total aproximado de atividades")


class _ActivityBookSettingsBase(BaseModel):
    seed: int | None = Field(default=None, title="Seed base", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito no final")


class ActivityBookSettings(BookMatterSettings, _ActivityBookSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class ActivityBookKind:
    descriptor = KindDescriptor(
        key="activity_book",
        label="Livro de atividades",
        description=(
            "Coletânea com seções mistas: labirintos, ligar pontos, caça-palavras, "
            "cruzadas, sudoku e criptogramas."
        ),
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = ActivityBookBriefing
    settings_schema = ActivityBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
