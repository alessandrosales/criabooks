from typing import Any

import pytest
from PIL import Image

from book_studio.generation.domain.image_provider import ImageProvider, generate_matching

WIDE_PANEL = (1536, 699)


class FixedCanvasProvider(ImageProvider):
    def __init__(self, *drawn: tuple[int, int]) -> None:
        super().__init__()
        self.sizes = {"square": (1024, 1024), "portrait": (1024, 1536), "landscape": (1536, 1024)}
        self.drawn = list(drawn)
        self.prompts: list[str] = []

    def generate(self, prompt: str, **_kwargs: Any) -> Image.Image:
        self.prompts.append(prompt)
        return Image.new("RGB", self.drawn[len(self.prompts) - 1], "white")


def test_panel_wider_than_every_canvas_is_drawn_once_with_a_crop_warning():
    provider = FixedCanvasProvider((1536, 1024))
    img = generate_matching(provider, "cena", target_size=WIDE_PANEL)
    assert img.size == (1536, 1024)
    assert len(provider.prompts) == 1
    assert "top and bottom edges will be trimmed, about 16%" in provider.prompts[0]


def test_image_already_in_the_panel_shape_is_accepted():
    provider = FixedCanvasProvider(WIDE_PANEL)
    generate_matching(provider, "cena", target_size=WIDE_PANEL)
    assert len(provider.prompts) == 1


def test_wrong_orientation_is_still_redrawn():
    provider = FixedCanvasProvider((1024, 1536), (1536, 1024))
    img = generate_matching(provider, "cena", target_size=WIDE_PANEL)
    assert img.size == (1536, 1024) and len(provider.prompts) == 2


@pytest.mark.parametrize("target", [(2550, 3300), (1024, 1536), (1024, 1024)])
def test_page_that_fits_a_canvas_gets_no_crop_warning(target: tuple[int, int]):
    provider = FixedCanvasProvider(target)
    generate_matching(provider, "cena", target_size=target)
    assert len(provider.prompts) == 1 and "CROP" not in provider.prompts[0]
