"""Coloring book Kind. Generators are ported from v1 in phase 2 (docs/produto/roadmap.md)."""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GeneratorSource,
    KindDescriptor,
    Stage,
    ValidationIssue,
)


class Category(StrEnum):
    KIDS = "kids"
    COZY = "cozy"
    KAWAII = "kawaii"
    ADULT = "adult"


class ColoringBookBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        title="Tema",
        description="Do que o livro trata. Ex.: animais da floresta.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    audience: str = Field(min_length=3, title="Público", description="Ex.: crianças de 4 a 8 anos.")
    category: Category = Field(
        default=Category.KIDS,
        title="Categoria",
        json_schema_extra={
            "x-enum-labels": {
                "kids": "Infantil",
                "cozy": "Aconchegante",
                "kawaii": "Kawaii",
                "adult": "Adulto",
            }
        },
    )
    page_count: int = Field(default=24, ge=1, le=200, title="Páginas ilustradas")


class ColoringBookSettings(BaseModel):
    trim: str = Field(default="letter_8.5x11", title="Formato")
    blank_verso: bool = Field(default=True, title="Verso em branco")


class ColoringBookKind:
    descriptor = KindDescriptor(
        key="coloring_book",
        label="Livro de colorir",
        description="Line art P&B pronto para impressão, com elenco e estilo consistentes.",
        stages=tuple(Stage),
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = ColoringBookBriefing
    settings_schema = ColoringBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
