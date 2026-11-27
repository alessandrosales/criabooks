"""Coloring book Kind: briefing and settings schemas (phase 2: parity with v1).

The domain logic ported from v1 lives next to this file (presets, standards, brief,
story, identity, prompts, page_layout, typography). Workflows that span contexts
(generate a page, the autopilot, compose the PDF) live in ``book_studio.studio.coloring``.
"""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, Field
from pydantic.config import JsonDict

from book_studio.kinds.domain.kind import (
    GeneratorSource,
    KindDescriptor,
    Stage,
    ValidationIssue,
)
from book_studio.kinds.plugins.coloring_book.presets import CATEGORY_META, builtin_presets
from book_studio.kinds.plugins.coloring_book.prompts import PAGE_LAYOUT_PROMPTS
from book_studio.production.application.spec import PAGE_SIZES_IN, PRINT_PROFILES

Category = StrEnum("Category", {c["id"].upper(): c["id"] for c in CATEGORY_META})  # type: ignore[misc]


class AgeBand(StrEnum):
    UNSET = ""
    BABY = "0-3"
    PRESCHOOL = "3-5"
    EARLY = "6-9"
    MIDDLE = "10-14"
    TEEN = "teen"
    ADULT = "adult"


class StoryMode(StrEnum):
    NARRATIVE = "narrative"
    COLLECTION = "collection"


_PAGE_SIZE_LABELS = {
    "letter_8.5x11": 'Carta 8,5×11"',
    "a4": "A4",
    "square_8x8": 'Quadrado 8×8"',
    "square_8.5x8.5": 'Quadrado 8,5×8,5"',
    "square_8.25x8.25": 'Quadrado 8,25×8,25"',
    "6x9": '6×9"',
    "8x10": '8×10"',
    "5x8": '5×8"',
    "a5": "A5",
    "b6_jp": "B6 (Japão)",
    "manga_5x7.5": 'Mangá 5×7,5"',
    "formatinho_13.5x19": "Formatinho 13,5×19 cm",
    "americano_17x26": "Americano 17×26 cm",
    "br_21x28": "21×28 cm",
}
_LAYOUT_LABELS = {
    "single_full": "Ilustração de página inteira",
    "single_caption": "Ilustração com legenda",
    "manga_action": "Painéis de mangá",
    "manhwa_editorial": "Painéis de manhwa",
    "kawaii_stickers": "Grade de adesivos kawaii",
    "adult_medallion": "Medalhão adulto",
}

PageSize = StrEnum("PageSize", {k.replace(".", "_").upper(): k for k in PAGE_SIZES_IN})  # type: ignore[misc]
PageLayout = StrEnum("PageLayout", {k.upper(): k for k in PAGE_LAYOUT_PROMPTS})  # type: ignore[misc]
PrintProfileId = StrEnum("PrintProfileId", {k.upper(): k for k in PRINT_PROFILES})  # type: ignore[misc]
PresetId = StrEnum("PresetId", {p.id.upper(): p.id for p in builtin_presets()})  # type: ignore[misc]


class Paper(StrEnum):
    WHITE = "white"
    CREAM = "cream"


class CaptionStyle(StrEnum):
    BALLOON = "balloon"
    CAPTION = "caption"


class CaptionPosition(StrEnum):
    TOP = "top"
    BOTTOM = "bottom"


class FontFamily(StrEnum):
    SANS = "sans"
    SERIF = "serif"
    MONO = "mono"


class Provider(StrEnum):
    AUTO = ""
    CODEX = "codex"
    OPENAI = "openai"
    GEMINI = "gemini"


def _labels(mapping: dict[str, str]) -> JsonDict:
    return {"x-enum-labels": dict(mapping)}


class ColoringBookBriefing(BaseModel):
    theme: str = Field(
        min_length=3,
        max_length=1200,
        title="Ideia central",
        description="Do que o livro trata, em uma ou duas frases. Ex.: uma raposa que aprende a dividir.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    category: Category = Field(
        default=Category("kids"),
        title="Categoria",
        json_schema_extra=_labels({c["id"]: c["name"] for c in CATEGORY_META}),
    )
    age_band: AgeBand = Field(
        default=AgeBand.UNSET,
        title="Faixa etária",
        json_schema_extra=_labels(
            {
                "": "Automática pela categoria",
                "0-3": "0 a 3 anos",
                "3-5": "3 a 5 anos",
                "6-9": "6 a 9 anos",
                "10-14": "10 a 14 anos",
                "teen": "Adolescente",
                "adult": "Adulto",
            }
        ),
    )
    page_count: int = Field(default=24, ge=1, le=200, title="Páginas ilustradas")
    story_mode: StoryMode = Field(
        default=StoryMode.NARRATIVE,
        title="Formato da história",
        json_schema_extra=_labels(
            {"narrative": "História contínua", "collection": "Coleção de cenas avulsas"}
        ),
    )
    tone: str = Field(
        default="", max_length=200, title="Tom", description="Ex.: aconchegante e divertido."
    )
    moral: str = Field(default="", max_length=200, title="Mensagem / moral")
    protagonist_name: str = Field(default="", max_length=80, title="Nome do protagonista")
    world: str = Field(
        default="",
        max_length=1200,
        title="Mundo",
        description="Onde a história acontece e suas regras.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    avoid: str = Field(
        default="",
        max_length=1200,
        title="Evitar",
        description="Temas, elementos ou estilos que não podem aparecer.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class ColoringBookSettings(BaseModel):
    preset_id: PresetId | None = Field(
        default=None,
        title="Estilo (preset)",
        description="Vazio = estilo padrão da categoria.",
        json_schema_extra=_labels({p.id: f"{p.name} ({p.category})" for p in builtin_presets()}),
    )
    page_size: PageSize = Field(
        default=PageSize("letter_8.5x11"),
        title="Formato",
        json_schema_extra=_labels(_PAGE_SIZE_LABELS),
    )
    page_layout: PageLayout | None = Field(
        default=None,
        title="Layout das páginas",
        description="Vazio = layout padrão da categoria.",
        json_schema_extra=_labels(_LAYOUT_LABELS),
    )
    print_profile: PrintProfileId = Field(
        default=PrintProfileId("kdp_paperback"),
        title="Perfil de impressão",
        json_schema_extra=_labels({k: v.name for k, v in PRINT_PROFILES.items()}),
    )
    paper: Paper = Field(
        default=Paper.WHITE,
        title="Papel",
        json_schema_extra=_labels({"white": "Branco", "cream": "Creme"}),
    )
    author: str = Field(default="", max_length=120, title="Autor(a)")
    blank_verso: bool = Field(default=True, title="Verso em branco")
    include_title_page: bool = Field(default=True, title="Folha de rosto")
    include_belongs_to_page: bool = Field(default=True, title='Página "este livro pertence a"')
    include_color_test_page: bool = Field(default=True, title="Página de teste de cores")
    caption_enabled: bool = Field(default=False, title="Legendas nas páginas")
    caption_style: CaptionStyle = Field(
        default=CaptionStyle.BALLOON,
        title="Estilo da legenda",
        json_schema_extra=_labels({"balloon": "Balão de fala", "caption": "Legenda"}),
    )
    caption_position: CaptionPosition = Field(
        default=CaptionPosition.BOTTOM,
        title="Posição da legenda",
        json_schema_extra=_labels({"top": "Topo", "bottom": "Base"}),
    )
    caption_font_family: FontFamily = Field(
        default=FontFamily.SANS,
        title="Fonte da legenda",
        json_schema_extra=_labels(
            {"sans": "Sem serifa", "serif": "Com serifa", "mono": "Monoespaçada"}
        ),
    )
    caption_font_bold: bool = Field(default=False, title="Legenda em negrito")
    caption_font_size: float = Field(
        default=0.032, ge=0.01, le=0.08, title="Tamanho da legenda (fração da largura)"
    )
    cover_include: bool = Field(default=True, title="Incluir capa")
    cover_color: bool = Field(default=True, title="Capa colorida")
    provider: Provider = Field(
        default=Provider.AUTO,
        title="Provedor de IA",
        json_schema_extra=_labels(
            {
                "": "Automático",
                "codex": "ChatGPT (assinatura)",
                "openai": "OpenAI (API)",
                "gemini": "Gemini (API)",
            }
        ),
    )
    model: str = Field(
        default="",
        max_length=80,
        title="Modelo",
        description="Vazio = padrão do provedor.",
        json_schema_extra={
            "x-depends-on": "provider",
            "x-options-by": {
                "": [
                    {"value": "", "label": "Padrão do provedor"},
                    {"value": "gpt-5.4-mini", "label": "gpt-5.4-mini (ChatGPT)"},
                    {"value": "gpt-5.4", "label": "gpt-5.4 (ChatGPT)"},
                    {"value": "gpt-image-1", "label": "gpt-image-1 (OpenAI)"},
                    {
                        "value": "imagen-3.0-generate-002",
                        "label": "imagen-3.0-generate-002 (Gemini)",
                    },
                ],
                "codex": [
                    {"value": "", "label": "Padrão (gpt-5.4-mini)"},
                    {"value": "gpt-5.4-mini", "label": "gpt-5.4-mini"},
                    {"value": "gpt-5.4", "label": "gpt-5.4"},
                    {"value": "gpt-5.5", "label": "gpt-5.5"},
                    {"value": "gpt-5.6-luna", "label": "gpt-5.6-luna"},
                    {"value": "gpt-5.6-terra", "label": "gpt-5.6-terra"},
                    {"value": "gpt-5.6-sol", "label": "gpt-5.6-sol"},
                    {"value": "gpt-6-luna", "label": "gpt-6-luna"},
                    {"value": "gpt-6-sol", "label": "gpt-6-sol"},
                    {"value": "gpt-6.1-terra", "label": "gpt-6.1-terra"},
                    {"value": "gpt-6.1-sol", "label": "gpt-6.1-sol"},
                    {"value": "gpt-6.2-astra", "label": "gpt-6.2-astra"},
                    {"value": "gpt-6.2-sol", "label": "gpt-6.2-sol"},
                ],
                "openai": [
                    {"value": "", "label": "Padrão (gpt-image-1)"},
                    {"value": "gpt-image-1", "label": "gpt-image-1"},
                    {"value": "dall-e-3", "label": "dall-e-3"},
                ],
                "gemini": [
                    {"value": "", "label": "Padrão (imagen-3.0-generate-002)"},
                    {"value": "imagen-3.0-generate-002", "label": "imagen-3.0-generate-002"},
                    {
                        "value": "imagen-3.0-fast-generate-001",
                        "label": "imagen-3.0-fast-generate-001",
                    },
                ],
            },
        },
    )
    style_prompt: str = Field(
        default="",
        max_length=4000,
        title="Prompt de estilo",
        description="Vazio = prompt do preset. Aplica-se a todas as imagens do livro.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )
    negative_prompt: str = Field(
        default="",
        max_length=2000,
        title="Prompt negativo",
        description="Vazio = negativo do preset.",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


COLORING_STAGES: tuple[Stage, ...] = (
    Stage.BRIEFING,
    Stage.IDENTITY,
    Stage.PAGES,
    Stage.EXPORT,
)


class ColoringBookKind:
    descriptor = KindDescriptor(
        key="coloring_book",
        label="Livro de colorir",
        description="Line art P&B pronto para impressão, com elenco e estilo consistentes.",
        stages=COLORING_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = ColoringBookBriefing
    settings_schema = ColoringBookSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
