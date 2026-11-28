"""AI judge for generated images: catches defects in one image and redraws it before it ships.

Every illustrated Kind draws images that can come out wrong in ways a prompt cannot prevent
(a twisted arm, an extra finger, a number on a shirt that has none). Instead of losing the
whole page, the image is shown to a vision model that checks anatomy, outfits, stray text and
artifacts; when it finds a real problem, the image is redrawn with the defects spelled out.

The judge is best effort: when no vision model is available or it fails, the image is
accepted unchanged. Cost: one short vision call per image plus one extra drawing per defect.
"""

from __future__ import annotations

import io
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from PIL import Image

from book_studio.config import get_settings
from book_studio.generation.application.handlers import check_cancelled
from book_studio.studio import guide

log = logging.getLogger(__name__)

_KEYS = {
    "anatomy": (
        "corpos sem deformações visíveis: braços, pernas, mãos (cinco dedos), pés e rostos "
        "com forma e proporção naturais; nenhum membro torto, duplicado, fundido ou faltando"
    ),
    "outfit": (
        "cada personagem presente veste exatamente o que a descrição dele diz (cores, números, "
        "óculos, acessórios); nenhum personagem usa a roupa de outro"
    ),
    "text": (
        "só aparece o texto esperado, escrito corretamente; nenhum texto, letra ou número "
        "inventado ou ilegível (números de camisa só se a descrição os prevê)"
    ),
    "artifacts": "sem artefatos graves: objetos fundidos, bordas rasgadas, sujeira ou rabiscos",
}

_STRICT = (
    "Seja criterioso mas justo: marque ok=false só para defeitos claros e visíveis, que um "
    "leitor notaria no livro impresso. Imperfeições de estilo, pinceladas e detalhes pequenos "
    "NÃO são defeitos."
)


@dataclass(frozen=True)
class Verdict:
    ok: bool
    problems: tuple[str, ...] = ()


@dataclass
class JudgedImage:
    image: Image.Image
    attempts: int = 1
    ok: bool = True
    problems: list[str] = field(default_factory=list)
    judged: bool = False

    def summary(self) -> dict[str, Any]:
        return {"attempts": self.attempts, "ok": self.ok, "problems": self.problems[:6]}


def enabled() -> bool:
    return get_settings().image_judge_retries > 0


def judge_image(image: Image.Image, context: str) -> Verdict | None:
    """Asks the vision model to review ``image``; None when it cannot be judged."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    prompt = f"{_STRICT}\n\nO que a imagem deve conter:\n{context.strip() or 'livre'}"
    try:
        review = guide.ask_review(
            guide.review_instructions(_KEYS), prompt, tuple(_KEYS), image=buf.getvalue()
        )
    except Exception as exc:
        log.warning("image judge unavailable: %s", exc)
        return None
    problems = tuple(
        f"{key}: {review[key]['notes']}".strip()
        for key in _KEYS
        if not review[key]["ok"] and review[key]["notes"]
    )
    return Verdict(ok=bool(review["ok"]), problems=problems)


def correction_note(problems: list[str] | tuple[str, ...]) -> str:
    listing = "\n".join(f"- {p}" for p in problems)
    return (
        "CORREÇÃO OBRIGATÓRIA: a versão anterior desta imagem saiu com defeitos. Desenhe de novo "
        f"a mesma cena sem eles:\n{listing}"
    )


def generate_judged(
    draw: Callable[[str], Image.Image],
    prompt: str,
    context: str,
    *,
    retries: int | None = None,
) -> JudgedImage:
    """Draws with ``draw(prompt)``, judges, and redraws up to ``retries`` times on defects."""
    limit = get_settings().image_judge_retries if retries is None else retries
    image = draw(prompt)
    if limit <= 0:
        return JudgedImage(image)
    result = JudgedImage(image)
    for attempt in range(limit + 1):
        check_cancelled()
        verdict = judge_image(image, context)
        if verdict is None:
            result.image = image
            return result
        result.judged = True
        result.attempts = attempt + 1
        result.image = image
        result.ok = verdict.ok
        result.problems = list(verdict.problems)
        if verdict.ok or attempt == limit:
            return result
        log.info("image judge asked for a redraw (attempt %d): %s", attempt + 1, verdict.problems)
        image = draw(f"{prompt}\n\n{correction_note(verdict.problems)}")
    return result
