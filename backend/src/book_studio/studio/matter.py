"""Builds a book's front/back matter from its settings, and checks it before export."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from book_studio.kinds.domain.matter_settings import BookMatterSettings
from book_studio.production.application.rendering import (
    DEFAULT_IMPRINT,
    BookMatter,
    CopyrightInfo,
    PageOp,
    TextPage,
    missing_font,
)

# The "Look Inside" sample shows the first pages: past this many pages before the first
# illustration, buyers see mostly text.
LOOK_INSIDE_FRONT_PAGES = 5


def matter_settings(settings: BookMatterSettings | Mapping[str, Any]) -> BookMatterSettings:
    if isinstance(settings, BookMatterSettings):
        return settings
    return BookMatterSettings.model_validate(dict(settings))


def build_matter(
    settings: BookMatterSettings | Mapping[str, Any],
    *,
    title: str,
    language: str,
    personal_use: bool = False,
) -> BookMatter:
    """Copyright, welcome, thank-you, more-books and about pages as the settings ask for them.

    The welcome page needs text; the thank-you page falls back to localized wording.
    """
    s = matter_settings(settings)
    author, imprint = s.author.strip(), s.imprint.strip()
    copyright_page = (
        CopyrightInfo(
            title=title,
            holder=author or imprint or DEFAULT_IMPRINT,
            year=s.copyright_year or datetime.now(UTC).year,
            imprint=imprint,
            isbn=s.isbn.strip(),
            personal_use=personal_use,
        )
        if s.include_copyright_page
        else None
    )
    welcome = TextPage(s.welcome_title.strip(), s.welcome_text.strip())
    return BookMatter(
        language=language,
        copyright=copyright_page,
        welcome=welcome if s.include_welcome_page and welcome.text else None,
        thanks=(
            TextPage(s.thanks_title.strip(), s.thanks_text.strip())
            if s.include_thanks_page
            else None
        ),
        review_url=s.review_url.strip(),
        more_books_url=s.more_books_url.strip(),
        author=author,
        author_bio=s.author_bio.strip(),
        about=s.include_about_page,
        imprint=imprint,
    )


def matter_issues(ops: Sequence[PageOp], language: str) -> tuple[list[str], list[str]]:
    """(errors, warnings) about fonts and the pages shown before the first illustration."""
    errors: list[str] = []
    warnings: list[str] = []
    missing = missing_font(language)
    if missing:
        errors.append(missing)
    front = 0
    for op in ops:
        if op.kind in ("illustration", "front"):
            break
        if op.kind != "cover":
            front += 1
    if front > LOOK_INSIDE_FRONT_PAGES:
        warnings.append(
            f"{front} páginas antes da primeira ilustração: o Look Inside da Amazon mostra as "
            "primeiras páginas, então considere desligar alguma página inicial."
        )
    return errors, warnings
