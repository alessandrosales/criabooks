"""Planner / journal Kind (``planner``): procedural stationery pages."""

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
from book_studio.kinds.domain.matter_settings import BookMatterSettings
from book_studio.kinds.plugins._illustrated.identity import PROVIDER_MODEL_EXTRA
from book_studio.kinds.plugins.manga.kind import ComicProvider


class PlannerTemplate(StrEnum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"
    DAILY = "daily"
    HABIT_TRACKER = "habit_tracker"
    LINED = "lined"
    DOT_GRID = "dot_grid"
    JOURNAL = "journal"


TEMPLATE_LABELS: dict[str, str | int | float | None] = {
    "monthly": "Calendário mensal",
    "weekly": "Semana",
    "daily": "Dia (agenda)",
    "habit_tracker": "Rastreador de hábitos",
    "lined": "Pautada",
    "dot_grid": "Pontilhada",
    "journal": "Diário com pergunta",
}


class PlannerBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Organização", "Bem-estar"],
        min_length=1,
        title="Temas",
        description="Um por linha. Dão nome aos blocos e às perguntas do diário.",
    )
    audience: str = Field(default="adultos", min_length=3, title="Público")
    puzzle_count: int = Field(default=60, ge=4, le=400, title="Quantidade de páginas")


class _PlannerSettingsBase(BaseModel):
    year: int = Field(default=2027, ge=2024, le=2100, title="Ano")
    start_month: int = Field(default=1, ge=1, le=12, title="Mês inicial")
    templates: list[PlannerTemplate] = Field(
        default_factory=lambda: [
            PlannerTemplate.MONTHLY,
            PlannerTemplate.WEEKLY,
            PlannerTemplate.DAILY,
            PlannerTemplate.HABIT_TRACKER,
            PlannerTemplate.JOURNAL,
        ],
        min_length=1,
        title="Modelos de página (em sequência)",
        json_schema_extra={"x-enum-labels": dict(TEMPLATE_LABELS)},
    )
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=False, title="Incluir gabarito")
    provider: ComicProvider = Field(
        default=ComicProvider.AUTO,
        title="Provedor de imagem",
        json_schema_extra={
            "x-enum-labels": {
                "": "Automático",
                "codex": "ChatGPT (assinatura)",
                "openai": "OpenAI (API)",
                "gemini": "Gemini (API)",
            }
        },
    )
    model: str = Field(
        default="",
        max_length=80,
        title="Modelo",
        description="Vazio = padrão do provedor.",
        json_schema_extra=dict(PROVIDER_MODEL_EXTRA),
    )
    style_prompt: str = Field(
        default="",
        max_length=2000,
        title="Notas de estilo",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class PlannerSettings(BookMatterSettings, _PlannerSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class PlannerKind:
    descriptor = KindDescriptor(
        key="planner",
        label="Planner / diário",
        description="Calendários, semanas, agenda diária, hábitos e diário com perguntas.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = PlannerBriefing
    settings_schema = PlannerSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
