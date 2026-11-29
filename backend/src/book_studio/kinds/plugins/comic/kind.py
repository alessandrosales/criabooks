"""Western Comic / Graphic Novel Kind (Fase 5): LTR reading, full color, PDF + EPUB FXL."""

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


class ComicTrim(StrEnum):
    US_COMIC = "6.69x9.61"
    SEVEN_TEN = "7x10"


class ComicBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        max_length=1200,
        title="Sinopse da edição",
        description=(
            "A ideia em poucas linhas: o que acontece e por que importa. "
            "Elenco, mundo e tom ficam no guia da história."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    page_count: int = Field(default=16, ge=2, le=200, title="Páginas da edição")
    avoid: str = Field(
        default="",
        max_length=600,
        title="Evitar",
        description="Temas, elementos visuais ou palavras que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class _ComicSettingsBase(BaseModel):
    trim: ComicTrim = Field(
        default=ComicTrim.US_COMIC,
        title="Formato",
        json_schema_extra={
            "x-enum-labels": {
                "6.69x9.61": "Comic EUA (6,69x9,61 pol)",
                "7x10": "Graphic Novel (7x10 pol)",
            }
        },
    )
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


class ComicSettings(BookMatterSettings, _ComicSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class ComicKind:
    descriptor = KindDescriptor(
        key="comic",
        label="HQ / Comic",
        description="Quadrinho colorido com leitura LTR, grade de painéis, balões, PDF e EPUB FXL.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = ComicBriefing
    settings_schema = ComicSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
