"""Regression tests for Book.synopsis across puzzles, comics and prose studios.

Guards against reading non-existent ``GuideBible.premise`` instead of ``summary``/``logline``.
"""

from __future__ import annotations

from book_studio.identity.application.service import IdentityProfile
from book_studio.kinds.plugins.prose_book.kind import ProseBookBriefing, ProseBookSettings
from book_studio.shared.ids import WorkspaceId
from book_studio.studio.comics.book import ComicBook
from book_studio.studio.guide import GuideBible
from book_studio.studio.print_export import CoverState
from book_studio.studio.prose.book import ProseBook
from book_studio.studio.puzzles.book import PuzzleBook

WS = WorkspaceId("local")


def _identity(bible: GuideBible | None) -> IdentityProfile:
    return IdentityProfile(
        workspace_id=WS,
        publication_id="pub-1",
        bible=bible.model_dump() if bible is not None else None,
        characters=(),
        anchor_revision_id=None,
        story={},
    )


def _puzzle_book(
    bible: GuideBible | None,
    *,
    themes: list[str] | None = None,
) -> PuzzleBook:
    return PuzzleBook(
        ws=WS,
        id="pub-1",
        kind="papercraft",
        title="Papel em Forma",
        language="pt-BR",
        briefing_raw={"themes": themes} if themes else None,
        settings_raw={},
        sections=[],
        pages=[],
        identity=_identity(bible),
        cover=CoverState(page_id="cov-1"),
    )


def _comic_book(bible: GuideBible | None, *, theme: str = "") -> ComicBook:
    return ComicBook(
        ws=WS,
        id="pub-1",
        kind="manga",
        title="Crônicas",
        language="pt-BR",
        briefing_raw={"theme": theme} if theme else None,
        settings_raw={},
        identity=_identity(bible),
        pages=[],
        body_section_id="sec-1",
        cover=CoverState(page_id="cov-1"),
    )


def _prose_book(bible: GuideBible | None, *, premise: str = "") -> ProseBook:
    briefing = ProseBookBriefing(premise=premise) if premise else None
    return ProseBook(
        ws=WS,
        id="pub-1",
        kind="prose_book",
        title="Caderno",
        language="pt-BR",
        briefing=briefing,
        settings=ProseBookSettings(),
        settings_raw={},
        chapters=[],
        body_section_id="sec-1",
        identity=_identity(bible),
        cover=CoverState(page_id="cov-1"),
    )


def test_puzzle_synopsis_prefers_summary_then_logline_then_themes() -> None:
    both = GuideBible(summary="Sinopse completa", logline="Premissa curta")
    only_logline = GuideBible(summary="", logline="Premissa curta")
    empty = GuideBible(summary="", logline="")

    assert _puzzle_book(both, themes=["Cubos"]).synopsis == "Sinopse completa"
    assert _puzzle_book(only_logline, themes=["Cubos"]).synopsis == "Premissa curta"
    assert _puzzle_book(empty, themes=["Cubos", "Pirâmides"]).synopsis == (
        "Coletânea de atividades temáticas: Cubos, Pirâmides."
    )
    assert _puzzle_book(None, themes=["Cubos"]).synopsis == (
        "Coletânea de atividades temáticas: Cubos."
    )
    assert _puzzle_book(None).synopsis == ""


def test_comic_synopsis_prefers_summary_then_logline_then_theme() -> None:
    both = GuideBible(summary="Arco principal", logline="Gancho curto")
    only_logline = GuideBible(summary="", logline="Gancho curto")
    empty = GuideBible(summary="", logline="")

    assert _comic_book(both, theme="Aventura").synopsis == "Arco principal"
    assert _comic_book(only_logline, theme="Aventura").synopsis == "Gancho curto"
    assert _comic_book(empty, theme="Aventura").synopsis == "Aventura"
    assert _comic_book(None, theme="Aventura").synopsis == "Aventura"
    assert _comic_book(None).synopsis == ""


def test_prose_synopsis_prefers_summary_then_logline_then_briefing_premise() -> None:
    both = GuideBible(summary="Sinopse editorial", logline="Linha-guia")
    only_logline = GuideBible(summary="", logline="Linha-guia")
    empty = GuideBible(summary="", logline="")

    assert _prose_book(both, premise="Ideia inicial").synopsis == "Sinopse editorial"
    assert _prose_book(only_logline, premise="Ideia inicial").synopsis == "Linha-guia"
    assert _prose_book(empty, premise="Ideia inicial").synopsis == "Ideia inicial"
    assert _prose_book(None, premise="Ideia inicial").synopsis == "Ideia inicial"
    assert _prose_book(None).synopsis == ""
