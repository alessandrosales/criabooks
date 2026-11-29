"""Interior and cover must agree on the trim size, including sizes missing from PAGE_SIZES_IN."""

import pytest

from book_studio.production.domain.print_profile import PRINT_PROFILES
from book_studio.studio import print_export


@pytest.mark.parametrize(
    ("trim", "expected"),
    [
        ("6.69x9.61", (6.69, 9.61)),
        ("7x10", (7.0, 10.0)),
        ("b6", (5.039, 7.165)),
        ("a5", (5.827, 8.268)),
        ("6x9", (6.0, 9.0)),
    ],
)
def test_interior_and_cover_use_the_same_trim(trim: str, expected: tuple[float, float]) -> None:
    raw = {"trim": trim}
    cfg = print_export.book_config_for(
        title="t", author="", language="en", settings_raw=raw, pages=20
    )
    _, cover_trim = print_export.resolve_page_size(raw)
    assert cfg.trim_size_in == cover_trim == expected


def test_unknown_trim_falls_back_to_default() -> None:
    cfg = print_export.book_config_for(
        title="t", author="", language="en", settings_raw={"trim": "bogus"}, pages=20
    )
    assert cfg.trim_size_in == (6.0, 9.0)


def test_kdp_accepts_its_standard_comic_trims() -> None:
    kdp = PRINT_PROFILES["kdp_paperback"]
    assert {"6.69x9.61", "7x10", "5.5x8.5"} <= kdp.supported_sizes
