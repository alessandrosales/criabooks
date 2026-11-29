"""Conventional prose book Kind (``prose_book``): chapters, optional figures, PDF + epub_reflow."""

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


class BookGenre(StrEnum):
    FICTION = "fiction"
    NONFICTION = "nonfiction"
    TECHNICAL = "technical"
    BIOGRAPHY = "biography"
    POETRY = "poetry"


class IllustrationLevel(StrEnum):
    NONE = "none"
    ORNAMENTAL = "ornamental"
    SPOT = "spot"
    FIGURES = "figures"
    RICH = "rich"


class BookTrim(StrEnum):
    FIVE_EIGHT = "5x8"
    FIVE_HALF = "5.5x8.5"
    SIX_NINE = "6x9"
    SEVEN_TEN = "7x10"


class ProseBookBriefing(BaseModel):
    premise: str = Field(
        min_length=3,
        max_length=2000,
        title="Premissa do livro",
        description=(
            "A ideia ou tese central em poucas linhas. Personagens, tom e regras ficam no guia."
        ),
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    genre: BookGenre = Field(
        default=BookGenre.FICTION,
        title="Gênero",
        json_schema_extra={
            "x-enum-labels": {
                "fiction": "Ficção",
                "nonfiction": "Não ficção",
                "technical": "Técnico / didático",
                "biography": "Biografia",
                "poetry": "Poesia",
            }
        },
    )
    chapter_count: int = Field(default=10, ge=1, le=120, title="Quantidade de capítulos")
    audience: str = Field(default="adultos", min_length=3, title="Público")
    avoid: str = Field(
        default="",
        max_length=600,
        title="Evitar",
        description="Temas, termos ou abordagens que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class _ProseBookSettingsBase(BaseModel):
    dedication: str = Field(
        default="",
        max_length=300,
        title="Dedicatória (opcional)",
        json_schema_extra={"x-ui-suggest": True},
    )
    trim: BookTrim = Field(
        default=BookTrim.SIX_NINE,
        title="Formato impresso",
        json_schema_extra={
            "x-enum-labels": {
                "5x8": "5x8 pol (bolso)",
                "5.5x8.5": "5,5x8,5 pol (romance)",
                "6x9": "6x9 pol (padrão KDP)",
                "7x10": "7x10 pol (técnico / figuras)",
            }
        },
    )
    illustration_level: IllustrationLevel = Field(
        default=IllustrationLevel.NONE,
        title="Nível de ilustração",
        json_schema_extra={
            "x-enum-labels": {
                "none": "Somente texto",
                "ornamental": "Ornamental (vinhetas)",
                "spot": "Ilustrações pontuais",
                "figures": "Figuras e diagramas",
                "rich": "Rico em imagens",
            }
        },
    )
    font_size_pt: float = Field(default=11.0, ge=9.5, le=13.0, title="Corpo da fonte (pt)")
    open_on_recto: bool = Field(default=True, title="Abrir capítulos em página ímpar (recto)")


class ProseBookSettings(BookMatterSettings, _ProseBookSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class ProseBookKind:
    descriptor = KindDescriptor(
        key="prose_book",
        label="Livro convencional",
        description="Texto em capítulos com figuras opcionais, PDF diagramado e EPUB reflowable.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL, GeneratorSource.UPLOAD),
    )
    briefing_schema = ProseBookBriefing
    settings_schema = ProseBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
