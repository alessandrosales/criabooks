"""AI judge for generated images: catches defects in one image and redraws it before it ships.

Every illustrated Kind draws images that can come out wrong in ways a prompt cannot prevent
(a twisted arm, an extra finger, a number on a shirt that has none). Instead of losing the
whole page, the image is shown to a vision model that checks anatomy, outfits, stray text and
artifacts, and compares the cast with the official character sheets. When it finds a real
problem, only the defect is edited; the image is redrawn from scratch if the edit did not help.

The judge is best effort: when no vision model is available or it fails, the image is
accepted unchanged. Cost: one short vision call per image plus one extra drawing per correction.
"""

from __future__ import annotations

import io
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from PIL import Image

from book_studio.config import get_settings
from book_studio.generation.application.handlers import check_cancelled
from book_studio.generation.application.images import ProviderError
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

_IDENTITY = (
    "cada personagem presente é o mesmo do character sheet oficial dele: rosto, cabelo, "
    "proporções e roupa iguais (pose, expressão e ângulo podem mudar; ignore diferenças de cor "
    "se a imagem avaliada for em preto e branco)"
)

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


def _png(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


def judge_image(
    image: Image.Image, context: str, sheets: Sequence[tuple[str, bytes]] = ()
) -> Verdict | None:
    """Asks the vision model to review ``image``; None when it cannot be judged.

    ``sheets`` are the (name, PNG) character sheets of the cast the image must match."""
    keys = {**_KEYS, "identity": _IDENTITY} if sheets else _KEYS
    prompt = f"{_STRICT}\n\nO que a imagem deve conter:\n{context.strip() or 'livre'}"
    if sheets:
        listing = "; ".join(f"{i}. {name}" for i, (name, _data) in enumerate(sheets, start=2))
        prompt += (
            "\n\nA imagem 1 é a que você avalia. As demais são os character sheets oficiais, só "
            f"para comparação: {listing}."
        )
    try:
        review = guide.ask_review(
            guide.review_instructions(keys),
            prompt,
            tuple(keys),
            image=_png(image),
            references=[data for _name, data in sheets],
        )
    except Exception as exc:
        log.warning("image judge unavailable: %s", exc)
        return None
    problems = tuple(
        f"{key}: {review[key]['notes']}".strip()
        for key in keys
        if not review[key]["ok"] and review[key]["notes"]
    )
    return Verdict(ok=bool(review["ok"]), problems=problems)


def correction_note(problems: list[str] | tuple[str, ...]) -> str:
    listing = "\n".join(f"- {p}" for p in problems)
    return (
        "CORREÇÃO OBRIGATÓRIA: a versão anterior desta imagem saiu com defeitos. Desenhe de novo "
        f"a mesma cena sem eles:\n{listing}"
    )


def fix_note(problems: Sequence[str], context: str) -> str:
    listing = "\n".join(f"- {p}" for p in problems)
    return (
        "CORREÇÃO LOCALIZADA: a imagem atual está boa, exceto pelos defeitos abaixo. Corrija só "
        "esses pontos e mantenha todo o resto idêntico (composição, poses, cenário, traço, cores "
        f"e textos):\n{listing}\n\nO que a imagem deve conter:\n{context.strip() or 'livre'}"
    )


def generate_judged(
    draw: Callable[[str], Image.Image],
    prompt: str,
    context: str,
    *,
    fix: Callable[[str, bytes], Image.Image] | None = None,
    sheets: Sequence[tuple[str, bytes]] = (),
    retries: int | None = None,
) -> JudgedImage:
    """Draws with ``draw(prompt)``, judges, and corrects up to ``retries`` times.

    ``fix(instructions, png)`` edits the current image; without it every correction is a redraw.
    The result is the version with the fewest problems."""
    limit = get_settings().image_judge_retries if retries is None else retries
    image = draw(prompt)
    result = JudgedImage(image)
    if limit <= 0:
        return result
    fewest = 0
    for attempt in range(limit + 1):
        check_cancelled()
        verdict = judge_image(image, context, sheets)
        if verdict is None:
            if not result.judged:
                result.image = image
            return result
        found = 0 if verdict.ok else max(1, len(verdict.problems))
        improved = not result.judged or found < fewest
        if improved or found == fewest:
            fewest = found
            result.image = image
            result.ok = verdict.ok
            result.problems = list(verdict.problems)
        result.judged = True
        result.attempts = attempt + 1
        if verdict.ok or attempt == limit:
            return result
        log.info("image judge asked for a correction (%d): %s", attempt + 1, verdict.problems)
        try:
            if fix is not None and improved and verdict.problems:
                image = fix(fix_note(verdict.problems, context), _png(image))
            else:
                image = draw(f"{prompt}\n\n{correction_note(verdict.problems)}")
        except ProviderError as exc:
            check_cancelled()
            log.warning("image correction failed, keeping the best version: %s", exc)
            return result
    return result
