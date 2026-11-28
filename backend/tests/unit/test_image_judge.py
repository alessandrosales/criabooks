from PIL import Image

from book_studio.studio import image_judge
from book_studio.studio.image_judge import Verdict


def _img() -> Image.Image:
    return Image.new("RGB", (8, 8), "white")


def test_redraws_until_the_judge_accepts(monkeypatch):
    verdicts = iter([Verdict(False, ("anatomy: braço torto",)), Verdict(True)])
    monkeypatch.setattr(image_judge, "judge_image", lambda image, context: next(verdicts))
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
        image_judge, "judge_image", lambda image, context: Verdict(False, ("outfit: número 1",))
    )
    calls: list[str] = []
    result = image_judge.generate_judged(
        lambda t: calls.append(t) or _img(), "cena", "ctx", retries=1
    )

    assert not result.ok and result.attempts == 2 and len(calls) == 2
    assert result.problems == ["outfit: número 1"]


def test_accepts_the_image_when_the_judge_is_unavailable(monkeypatch):
    monkeypatch.setattr(image_judge, "judge_image", lambda image, context: None)
    calls: list[str] = []
    result = image_judge.generate_judged(
        lambda t: calls.append(t) or _img(), "cena", "ctx", retries=2
    )

    assert len(calls) == 1 and not result.judged and result.ok


def test_zero_retries_turns_the_judge_off(monkeypatch):
    def boom(image, context):
        raise AssertionError("judge must not run")

    monkeypatch.setattr(image_judge, "judge_image", boom)
    result = image_judge.generate_judged(lambda t: _img(), "cena", "ctx", retries=0)
    assert result.attempts == 1 and not result.judged
