"""Unit tests for visual anchor detail-level defaults, prompts and job payloads."""

from __future__ import annotations

from book_studio.kinds.plugins._illustrated.identity import (
    build_style_anchor_prompt,
    default_detail_level,
    kind_preset_path,
    kind_presets,
    parse_detail_level,
    preset_label,
)
from book_studio.kinds.plugins.coloring_book.identity import style_anchor_prompt
from book_studio.studio.coloring.jobs import AnchorPayload as ColoringAnchorPayload
from book_studio.studio.comics.jobs import AnchorPayload as ComicsAnchorPayload


def test_default_detail_level_is_low_for_manga_webtoon_manhwa() -> None:
    assert default_detail_level("manga") == "low"
    assert default_detail_level("webtoon") == "low"
    assert default_detail_level("manhwa") == "low"
    assert default_detail_level("comic") == "medium"
    assert default_detail_level("picture_book") == "medium"
    assert default_detail_level("kids") == "medium"


def test_parse_detail_level_falls_back_to_kind_default() -> None:
    assert parse_detail_level("high", "manga") == "high"
    assert parse_detail_level("medium", "webtoon") == "medium"
    assert parse_detail_level("low", "comic") == "low"
    assert parse_detail_level(None, "manga") == "low"
    assert parse_detail_level("invalid", "webtoon") == "low"
    assert parse_detail_level(None, "comic") == "medium"


def test_style_anchor_prompt_respects_detail_level() -> None:
    manga_default = build_style_anchor_prompt("manga", "", "Cidade noturna")
    assert "Detail level: LOW" in manga_default
    assert "key visual" not in manga_default.lower()

    manga_high = build_style_anchor_prompt("manga", "", "Cidade noturna", detail_level="high")
    assert "Detail level: HIGH" in manga_high

    webtoon_low = build_style_anchor_prompt("webtoon", "", "Escola moderna", detail_level="low")
    assert "Detail level: LOW" in webtoon_low
    assert "webtoon/manhwa" in webtoon_low.lower()


def test_coloring_style_anchor_prompt_includes_detail_level() -> None:
    prompt = style_anchor_prompt(
        style_context="Clean manga ink",
        world="Jardim tranquilo",
        detail_level="low",
    )
    assert "DETAIL LEVEL: LOW" in prompt


def test_anchor_job_payloads_accept_detail_level() -> None:
    assert ComicsAnchorPayload(detail_level="low").detail_level == "low"
    assert ComicsAnchorPayload().detail_level is None
    assert ColoringAnchorPayload(detail_level="high").detail_level == "high"
    assert ColoringAnchorPayload().detail_level is None


def test_kind_presets_discovered_for_manga_and_webtoon() -> None:
    manga_keys = kind_presets("manga")
    webtoon_keys = kind_presets("webtoon")
    assert len(manga_keys) >= 5
    assert len(webtoon_keys) >= 5
    assert all(k.startswith("manga/") for k in manga_keys)
    assert all(k.startswith("webtoon/") for k in webtoon_keys)

    first = kind_preset_path(manga_keys[0])
    assert first is not None and first.is_file()
    assert preset_label("manga/01-action-panels.png") == "Action panels"
    assert kind_preset_path("manga/../secret.png") is None
    assert kind_preset_path("unknown/nope.png") is None

    prompt_with_refs = build_style_anchor_prompt("manga", "", "Cidade", has_references=True)
    assert "style reference image(s)" in prompt_with_refs.lower()
