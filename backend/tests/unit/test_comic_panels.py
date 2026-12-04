import io
from types import SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from book_studio.generation.domain.image_provider import ProviderError
from book_studio.studio.comics import pipeline
from book_studio.studio.comics.book import ComicPageState


class FakeStore:
    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {"anchor": b"anchor", "sheet": _png()}

    def read(self, rev: str) -> bytes:
        return self.blobs[rev]

    def read_image(self, rev: str) -> Image.Image:
        return Image.open(io.BytesIO(self.blobs[rev]))

    def put_png(self, data: bytes, *_args: Any, **_kwargs: Any) -> str:
        rev = f"rev{len(self.blobs)}"
        self.blobs[rev] = data
        return rev

    def asset_of(self, _rev: str) -> None:
        return None

    def set_page_art(self, page: ComicPageState, rev: str) -> None:
        page.art_revision_id = rev

    def save_page(self, _page: ComicPageState) -> None:
        pass


class FakeProvider:
    model = None
    sizes = None

    def __init__(self, name: str, fail_on: str | None = None) -> None:
        self.name = name
        self.fail_on = fail_on
        self.calls: list[dict[str, Any]] = []

    def generate(self, prompt: str, **kwargs: Any) -> Image.Image:
        self.calls.append({"prompt": prompt, **kwargs})
        if self.fail_on and self.fail_on in prompt:
            raise ProviderError("cota esgotada")
        return Image.new("RGB", kwargs["target_size"], "white")


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def book() -> Any:
    lia = SimpleNamespace(name="Lia", sheet_revision_id="sheet")
    return SimpleNamespace(
        identity=SimpleNamespace(anchor_revision_id="anchor", characters=(lia,)),
        reading_direction="ltr",
        screentone=False,
        pages=[],
    )


@pytest.fixture
def use(monkeypatch: pytest.MonkeyPatch) -> Any:
    def install(provider: FakeProvider) -> FakeProvider:
        monkeypatch.setattr(pipeline, "_resolve_provider", lambda _book: (provider.name, None))
        monkeypatch.setattr(pipeline, "get_provider", lambda _name, model=None: provider)
        monkeypatch.setattr(pipeline, "_panel_prompt", lambda _book, p: p["prompt"])
        monkeypatch.setattr(pipeline, "_judge_context", lambda _book, _p: "")
        monkeypatch.setattr(pipeline, "compose_comic_page", lambda **_kwargs: _png())
        monkeypatch.setattr(
            pipeline.image_judge, "judge_image", lambda _image, _context, _sheets: None
        )
        return provider

    return install


def _page(*prompts: str) -> ComicPageState:
    return ComicPageState(id="p1", index=1, panels=[{"prompt": p} for p in prompts])


def test_failed_panel_marks_the_page_until_it_is_redrawn(book, use):
    store, page = FakeStore(), _page("Lia anda", "tempestade")
    use(FakeProvider("codex", fail_on="tempestade"))
    pipeline.render_comic_page(store, book, page)
    assert page.status == "error"
    assert page.error == "Falha ao gerar o(s) quadro(s) 2: cota esgotada"
    assert page.panels[0]["art_revision_id"]

    use(FakeProvider("codex"))
    pipeline.edit_comic_page(store, book, page, "mais luz", panel=1)
    assert page.status == "error"  # panel 2 is still missing

    pipeline.render_comic_page(store, book, page)
    assert page.status == "done" and page.error is None


def test_text_only_provider_draws_without_the_anchor(book, use):
    provider = use(FakeProvider("text-only"))
    page = _page("Lia anda")
    pipeline.render_comic_page(FakeStore(), book, page)
    assert page.status == "done"
    assert provider.calls[0]["style_reference"] is None


def test_edit_sends_the_character_sheets(book, use):
    store, page = FakeStore(), _page("floresta vazia")
    provider = use(FakeProvider("codex"))
    pipeline.render_comic_page(store, book, page)
    pipeline.edit_comic_page(store, book, page, "adicione a Lia")
    call = provider.calls[-1]
    assert call["edit_source"] is not None and call["keep_colors"]
    assert [name for name, _data in call["references"]] == ["Lia"]


def test_panel_receives_the_approved_scenes_that_came_before(book, use):
    store, page = FakeStore(), _page("Lia anda", "floresta vazia", "Lia corre")
    book.pages = [page]
    provider = use(FakeProvider("codex"))
    pipeline.render_comic_page(store, book, page)
    sent = [len(call["continuity"] or []) for call in provider.calls]
    assert sent == [0, 1, 2]  # nothing, previous panel, previous panel + first one with Lia

    page.panels[0]["qa"] = {"ok": False}
    scenes = pipeline._approved_scenes(book, page, 3)
    assert [s.revision_id for s in scenes] == [page.panels[1]["art_revision_id"]]


def test_panel_with_staging_sends_the_pose_guide(book, use):
    page = _page("Lia corre", "Lia sorri")
    raw = [{"character": "Lia", "pose": "running"}]
    page.panels[0]["staging"] = pipeline.staging.parse(raw, "Lia corre")
    provider = use(FakeProvider("codex"))
    pipeline.render_comic_page(FakeStore(), book, page)
    guided, free = provider.calls
    assert guided["pose_guide"] and "boneco azul = Lia, correndo" in guided["prompt"]
    assert free["pose_guide"] is None


def test_storyboard_keeps_the_warning_of_a_failed_panel(book, use):
    store, page = FakeStore(), _page("tempestade")
    use(FakeProvider("codex", fail_on="tempestade"))
    pipeline.render_comic_page(store, book, page)
    pipeline.render_comic_page(store, book, page, use_ai=False)
    assert page.status == "error"
