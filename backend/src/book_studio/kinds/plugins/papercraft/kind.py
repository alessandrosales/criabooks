"""Papercraft Kind (``papercraft``): printable cut-and-fold templates."""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)


class PapercraftModel(StrEnum):
    CUBE = "cube"
    BOX = "box"
    PYRAMID = "pyramid"


class PapercraftBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Animais", "Cidade"],
        min_length=1,
        title="Temas",
        description="Um por linha. Cada molde recebe um tema impresso na face principal.",
    )
    audience: str = Field(default="crianças", min_length=3, title="Público")
    puzzle_count: int = Field(default=12, ge=1, le=200, title="Quantidade de moldes")


class PapercraftSettings(BaseModel):
    models: list[PapercraftModel] = Field(
        default_factory=lambda: list(PapercraftModel),
        min_length=1,
        title="Moldes (em sequência)",
        json_schema_extra={
            "x-enum-labels": {"cube": "Cubo", "box": "Caixa", "pyramid": "Pirâmide"}
        },
    )
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=False, title="Incluir gabarito")


class PapercraftKind:
    descriptor = KindDescriptor(
        key="papercraft",
        label="Papercraft",
        description="Moldes para recortar, dobrar e colar: cubos, caixas e pirâmides temáticos.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL,),
    )
    briefing_schema = PapercraftBriefing
    settings_schema = PapercraftSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
