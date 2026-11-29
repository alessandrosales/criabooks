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
from book_studio.kinds.domain.matter_settings import BookMatterSettings
from book_studio.kinds.plugins._illustrated.identity import PROVIDER_MODEL_EXTRA
from book_studio.kinds.plugins.manga.kind import ComicProvider


class PapercraftModel(StrEnum):
    CUBE = "cube"
    BOX = "box"
    PYRAMID = "pyramid"
    TETRAHEDRON = "tetrahedron"
    TRIANGULAR_PRISM = "triangular_prism"
    PENTAGONAL_PRISM = "pentagonal_prism"
    HEXAGONAL_PRISM = "hexagonal_prism"
    OCTAHEDRON = "octahedron"
    HOUSE = "house"
    TALL_TOWER = "tall_tower"
    FLAT_TRAY = "flat_tray"
    CYLINDER = "cylinder"
    CONE = "cone"
    TRAPEZOID_PRISM = "trapezoid_prism"
    HEX_PYRAMID = "hex_pyramid"
    BIPYRAMID = "bipyramid"


class PapercraftBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Animais", "Cidade"],
        min_length=1,
        title="Temas",
        description="Um por linha. Cada molde recebe um tema impresso na face principal.",
    )
    audience: str = Field(default="crianças", min_length=3, title="Público")
    puzzle_count: int = Field(default=12, ge=1, le=200, title="Quantidade de moldes")


class _PapercraftSettingsBase(BaseModel):
    models: list[PapercraftModel] = Field(
        default_factory=lambda: list(PapercraftModel),
        min_length=1,
        title="Moldes prioritários (sem repetição)",
        json_schema_extra={
            "x-enum-labels": {
                "cube": "Cubo",
                "box": "Caixa",
                "pyramid": "Pirâmide",
                "tetrahedron": "Tetraedro",
                "triangular_prism": "Prisma triangular",
                "pentagonal_prism": "Prisma pentagonal",
                "hexagonal_prism": "Prisma hexagonal",
                "octahedron": "Octaedro",
                "house": "Casinha",
                "tall_tower": "Torre",
                "flat_tray": "Estojo",
                "cylinder": "Cilindro",
                "cone": "Cone",
                "trapezoid_prism": "Baú trapezoidal",
                "hex_pyramid": "Pirâmide hexagonal",
                "bipyramid": "Cristal",
            }
        },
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
        description="Ex.: estilo kawaii colorido, traço técnico limpo, paleta pastel.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class PapercraftSettings(BookMatterSettings, _PapercraftSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class PapercraftKind:
    descriptor = KindDescriptor(
        key="papercraft",
        label="Papercraft",
        description=(
            "Moldes criativos para recortar, dobrar e colar gerados sob medida para cada tema."
        ),
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = PapercraftBriefing
    settings_schema = PapercraftSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
