import io

import pytest
from PIL import Image

from book_studio.studio.comics import staging
from book_studio.studio.comics.book import keep_internal_fields

RAW = [{"character": "Lia", "pose": "running", "x": 0.2, "facing": "left", "distance": "far"}]


def test_invalid_entries_are_dropped_and_values_are_bounded():
    raw = [*RAW, {"character": "Tom", "pose": "flying"}, "lixo", {"pose": "standing"}]
    raw.append({"character": "Nino", "pose": "standing", "x": 7, "distance": "moon"})
    figures = staging.parse(raw, "cena")["figures"]
    assert [f["character"] for f in figures] == ["Lia", "Nino"]
    assert figures[1]["x"] == 1.0 and figures[1]["distance"] == "medium"
    assert staging.parse([], "cena") is None and staging.parse("x", "cena") is None


def test_staging_is_ignored_after_the_scene_is_rewritten():
    panel = {"prompt": "Lia corre", "staging": staging.parse(RAW, "Lia corre")}
    assert [f.name for f in staging.figures_of(panel)] == ["Lia"]
    panel["prompt"] = "Lia dorme"
    assert staging.figures_of(panel) == []


@pytest.mark.parametrize("pose", list(staging.POSES))
@pytest.mark.parametrize("x", [0.0, 1.0])
def test_mannequins_stay_inside_the_part_of_the_canvas_that_is_not_cropped(pose: str, x: float):
    figure = staging.Figure("Lia", pose, x, x == 0.0, "medium")
    png = staging.render([figure], (1536, 1024), (1536, 699))
    ink = Image.open(io.BytesIO(png)).convert("L").point(lambda v: 255 if v < 250 else 0)
    left, top, right, bottom = ink.getbbox()
    assert left > 0 and right < 1536
    assert top >= (1024 - 699) // 2 and bottom <= (1024 + 699) // 2


def test_script_edit_keeps_the_internal_fields_of_the_same_panel():
    old = [{"prompt": "a", "art_revision_id": "r1", "error": "falhou", "qa": {"ok": False}}]
    same = keep_internal_fields(old, [{"prompt": "b", "art_revision_id": "r1"}])
    moved = keep_internal_fields(old, [{"prompt": "b", "art_revision_id": "r2"}])
    assert same[0]["error"] == "falhou" and same[0]["prompt"] == "b" and "qa" in same[0]
    assert "error" not in moved[0]
