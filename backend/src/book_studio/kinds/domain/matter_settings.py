"""Publishing data shared by every Kind that exports a book (copyright and closing pages).

Kinds mix this in last (``class XSettings(BookMatterSettings, _XSettings)``) so these
fields come after the Kind's own ones in the settings form.
"""

from pydantic import BaseModel, Field


class BookMatterSettings(BaseModel):
    author: str = Field(default="", max_length=120, title="Autor(a)")
    imprint: str = Field(
        default="",
        max_length=120,
        title="Selo editorial (opcional)",
        description=(
            'Nome que aparece como "Published by". Com o ISBN gratuito do KDP a Amazon '
            'registra "Independently published"; um selo próprio exige ISBN próprio.'
        ),
    )
    isbn: str = Field(default="", max_length=32, title="ISBN (opcional)")
    copyright_year: int | None = Field(
        default=None, ge=1900, le=2200, title="Ano do copyright", description="Vazio = ano atual."
    )
    include_copyright_page: bool = Field(default=True, title="Página de copyright")
    include_welcome_page: bool = Field(
        default=True,
        title="Página de boas-vindas",
        description=(
            "Aparece quando há texto. Vem antes do conteúdo, e o Look Inside da Amazon mostra "
            "as primeiras páginas."
        ),
    )
    welcome_title: str = Field(
        default="",
        max_length=120,
        title="Título das boas-vindas",
        json_schema_extra={"x-ui-suggest": True},
    )
    welcome_text: str = Field(
        default="",
        max_length=1500,
        title="Texto das boas-vindas",
        description="No livro de colorir a IA escreve ao finalizar o livro. Vazio = sem a página.",
        json_schema_extra={"x-ui-widget": "textarea", "x-ui-suggest": True},
    )
    include_thanks_page: bool = Field(
        default=True,
        title="Página de agradecimento",
        description="Fecha o livro com um obrigado e o pedido de avaliação sincera na Amazon.",
    )
    thanks_title: str = Field(
        default="",
        max_length=120,
        title="Título do agradecimento",
        description="Vazio = padrão.",
        json_schema_extra={"x-ui-suggest": True},
    )
    thanks_text: str = Field(
        default="",
        max_length=600,
        title="Texto do agradecimento",
        description=(
            "No livro de colorir a IA escreve ao finalizar. "
            "Vazio = texto padrão no idioma do livro."
        ),
        json_schema_extra={"x-ui-widget": "textarea", "x-ui-suggest": True},
    )
    review_url: str = Field(
        default="",
        max_length=500,
        title="Link para avaliação (QR code)",
        description="Página do livro na Amazon ou de avaliação. Vazio = página sem QR code.",
    )
    more_books_url: str = Field(
        default="",
        max_length=500,
        title='Link "mais livros" (QR code)',
        description="Página de autor ou da série na Amazon. Vazio = sem a página “mais livros”.",
    )
    include_about_page: bool = Field(
        default=True, title="Página sobre o autor e a editora", description="Com o logo da editora."
    )
    author_bio: str = Field(
        default="",
        max_length=1200,
        title="Sobre o autor (opcional)",
        json_schema_extra={"x-ui-widget": "textarea", "x-ui-suggest": True},
    )
