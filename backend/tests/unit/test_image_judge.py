import json

from PIL import Image

from book_studio.generation.application.images import ProviderError
from book_studio.studio import image_judge
from book_studio.studio.image_judge import Verdict


def _img() -> Image.Image:
    return Image.new("RGB", (8, 8), "white")


def test_redraws_until_the_judge_accepts(monkeypatch):
    verdicts = iter([Verdict(False, ("anatomy: braço torto",)), Verdict(True)])
    monkeypatch.setattr(image_judge, "judge_image", lambda image, context, sheets: next(verdicts))
    prompts: list[str] = []

    def draw(text: str) -> Image.Image:
        prompts.append(text)
        return _img()

    result = image_judge.generate_judged(draw, "cena", "ctx", retries=2)

    assert result.ok and result.attempts == 2 and result.judged
    assert len(prompts) == 2
    assert "braço torto" in prompts[1] and "CORREÇÃO OBRIGATÓRIA" in prompts[1]


def test_gives_up_after_the_retry_budget_and_keeps_the_last_image(monkeypatch):
    monkeypatch.setattr(
        image_judge,
        "judge_image",
        lambda image, context, sheets: Verdict(False, ("outfit: número 1",)),
    )
    calls: list[str] = []
    result = image_judge.generate_judged(
        lambda t: calls.append(t) or _img(), "cena", "ctx", retries=1
    )

    assert not result.ok and result.attempts == 2 and len(calls) == 2
    assert result.problems == ["outfit: número 1"]


def test_accepts_the_image_when_the_judge_is_unavailable(monkeypatch):
    monkeypatch.setattr(image_judge, "judge_image", lambda image, context, sheets: None)
    calls: list[str] = []
    result = image_judge.generate_judged(
        lambda t: calls.append(t) or _img(), "cena", "ctx", retries=2
    )

    assert len(calls) == 1 and not result.judged and result.ok


def test_zero_retries_turns_the_judge_off(monkeypatch):
    def boom(image, context, sheets):
        raise AssertionError("judge must not run")

    monkeypatch.setattr(image_judge, "judge_image", boom)
    result = image_judge.generate_judged(lambda t: _img(), "cena", "ctx", retries=0)
    assert result.attempts == 1 and not result.judged


def _judge(monkeypatch, *verdicts: Verdict) -> None:
    queue = iter(verdicts)
    monkeypatch.setattr(image_judge, "judge_image", lambda image, context, sheets: next(queue))


def test_defect_is_edited_on_the_current_image_instead_of_redrawn(monkeypatch):
    _judge(monkeypatch, Verdict(False, ("anatomy: seis dedos",)), Verdict(True))
    drawn, fixed = _img(), _img()
    draws: list[str] = []
    fixes: list[str] = []

    result = image_judge.generate_judged(
        lambda t: draws.append(t) or drawn,
        "cena",
        "ctx",
        fix=lambda t, png: fixes.append(t) or fixed,
        retries=2,
    )

    assert result.ok and result.image is fixed
    assert len(draws) == 1 and "seis dedos" in fixes[0]


def test_redraws_when_the_edit_did_not_help_and_keeps_the_best_version(monkeypatch):
    one, two = Verdict(False, ("anatomy: mão",)), Verdict(False, ("anatomy: mão", "text: x"))
    _judge(monkeypatch, one, two, two)
    first = _img()
    images = iter([first, _img()])
    result = image_judge.generate_judged(
        lambda t: next(images), "cena", "ctx", fix=lambda t, png: _img(), retries=2
    )

    assert result.image is first and result.problems == ["anatomy: mão"]
    assert next(images, None) is None  # the second correction was a redraw


def test_failed_correction_keeps_the_image_already_drawn(monkeypatch):
    _judge(monkeypatch, Verdict(False, ("anatomy: mão",)))
    first = _img()

    def fix(text: str, png: bytes) -> Image.Image:
        raise ProviderError("cota esgotada")

    result = image_judge.generate_judged(lambda t: first, "cena", "ctx", fix=fix, retries=2)
    assert result.image is first and not result.ok


def test_sheets_are_sent_for_comparison_with_the_identity_check(monkeypatch):
    sent: dict = {}

    def llm(instructions, prompt, *, image=None, references=()):
        sent.update(instructions=instructions, prompt=prompt, references=references)
        return json.dumps({k: {"ok": True, "notes": ""} for k in [*image_judge._KEYS, "identity"]})

    monkeypatch.setattr(image_judge.guide, "available_text_providers", lambda: ["codex"])
    monkeypatch.setattr(image_judge.guide, "call_text_llm", llm)
    verdict = image_judge.judge_image(_img(), "ctx", [("Lia", image_judge._png(_img()))])

    assert verdict is not None and verdict.ok
    assert "'identity'" in sent["instructions"] and "2. Lia" in sent["prompt"]
    assert len(sent["references"]) == 1
