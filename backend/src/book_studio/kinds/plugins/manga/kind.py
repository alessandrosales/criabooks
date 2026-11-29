"""Manga Kind (Fase 5): RTL reading direction, B&W with screentone, EPUB FXL + PDF."""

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


class MangaDemographic(StrEnum):
    SHONEN = "shonen"
    SHOJO = "shojo"
    SEINEN = "seinen"
    JOSEI = "josei"
    KODOMO = "kodomo"


class MangaTrim(StrEnum):
    B6 = "b6"
    A5 = "a5"


class ComicProvider(StrEnum):
    AUTO = ""
    CODEX = "codex"
    OPENAI = "openai"
    GEMINI = "gemini"


class MangaBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        max_length=1200,
        title="Premissa do capítulo",
        description=(
            "A ideia em poucas linhas: o que acontece e por que importa. "
            "Elenco, mundo e tom ficam no guia da história."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    demographic: MangaDemographic = Field(
        default=MangaDemographic.SHONEN,
        title="Demografia",
        json_schema_extra={
            "x-enum-labels": {
                "shonen": "Shonen",
                "shojo": "Shojo",
                "seinen": "Seinen",
                "josei": "Josei",
                "kodomo": "Kodomo",
            }
        },
    )
    page_count: int = Field(default=16, ge=2, le=250, title="Páginas do capítulo")
    avoid: str = Field(
        default="",
        max_length=600,
        title="Evitar",
        description="Temas, elementos visuais ou palavras que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class _MangaSettingsBase(BaseModel):
    trim: MangaTrim = Field(
        default=MangaTrim.B6,
        title="Formato (tankobon)",
        json_schema_extra={"x-enum-labels": {"b6": "B6 (128x182 mm)", "a5": "A5 (148x210 mm)"}},
    )
    screentone: bool = Field(default=True, title="Aplicar retícula P&B")
    provider: ComicProvider = Field(
        default=ComicProvider.AUTO,
        title="Provedor de IA",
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


class MangaSettings(BookMatterSettings, _MangaSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class MangaKind:
    descriptor = KindDescriptor(
        key="manga",
        label="Mangá",
        description=(
            "Quadrinho P&B com retícula, leitura da direita para a esquerda (RTL) e EPUB FXL."
        ),
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = MangaBriefing
    settings_schema = MangaSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
