"""Webtoon / Manhwa Kind (Fase 5): vertical scroll strip + webtoon_strip output channel."""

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


class WebtoonChannel(StrEnum):
    WEBTOON_CANVAS = "webtoon_canvas"  # 800x1280 slices
    TAPAS = "tapas"  # 940px width


class WebtoonBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        max_length=1200,
        title="Sinopse do episódio",
        description=(
            "A ideia em poucas linhas: o que acontece e por que importa. "
            "Elenco, mundo e tom ficam no guia da história."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    page_count: int = Field(default=8, ge=2, le=60, title="Blocos verticais do episódio")
    avoid: str = Field(
        default="",
        max_length=600,
        title="Evitar",
        description="Temas, elementos visuais ou palavras que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class _WebtoonSettingsBase(BaseModel):
    channel: WebtoonChannel = Field(
        default=WebtoonChannel.WEBTOON_CANVAS,
        title="Canal de publicação",
        json_schema_extra={
            "x-enum-labels": {
                "webtoon_canvas": "WEBTOON Canvas (800x1280 px)",
                "tapas": "Tapas (940 px de largura)",
            }
        },
    )
    gutter_px: int = Field(default=90, ge=20, le=300, title="Espaço vertical entre quadros (px)")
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


class WebtoonSettings(BookMatterSettings, _WebtoonSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class WebtoonKind:
    descriptor = KindDescriptor(
        key="webtoon",
        label="Webtoon",
        description="Tira vertical colorida fatiada automaticamente para WEBTOON Canvas e Tapas.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = WebtoonBriefing
    settings_schema = WebtoonSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
