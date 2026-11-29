"""Picture book Kind (``picture_book``): full-page illustrations with the story text.

Composed by the comics studio with a single full-page panel; the image model draws the
page text inside the illustration, where it reads best.
"""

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
from book_studio.kinds.plugins._illustrated.identity import PROVIDER_MODEL_EXTRA
from book_studio.kinds.plugins.manga.kind import ComicProvider


class PictureBookBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        max_length=1200,
        title="Ideia da história",
        description=(
            "O que acontece e por que importa, em poucas linhas. "
            "Personagens, mundo e tom ficam no guia da história."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    age_band: str = Field(default="3 a 6 anos", min_length=2, max_length=40, title="Faixa etária")
    page_count: int = Field(default=24, ge=8, le=64, title="Páginas ilustradas")
    avoid: str = Field(
        default="",
        max_length=600,
        title="Evitar",
        description="Temas, elementos visuais ou palavras que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class _PictureBookSettingsBase(BaseModel):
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
        description="Ex.: aquarela suave, traço de lápis de cor, paleta pastel.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class PictureBookSettings(BookMatterSettings, _PictureBookSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class PictureBookKind:
    descriptor = KindDescriptor(
        key="picture_book",
        label="Livro ilustrado infantil",
        description="Páginas inteiras ilustradas em cores com o texto da história, PDF e EPUB FXL.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = PictureBookBriefing
    settings_schema = PictureBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
