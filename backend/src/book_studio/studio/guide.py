"""Story guide shared by every Kind studio (comics, prose, puzzles).

The coloring book introduced the flow: the briefing keeps only intent and constraints,
and the story guide owns tone, world rules, cast and plan. This module holds the parts
every other studio reuses: the guide document stored in the identity bible, its LLM
generation with each Kind's own guidelines, cast syncing and the AI review helpers.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable, Sequence
from typing import Any

from fastapi import UploadFile
from PIL import Image
from pydantic import BaseModel, Field

from book_studio.generation.application.llm import (
    LLMError,
    available_text_providers,
    call_text_llm,
    extract_json_object,
)
from book_studio.identity.application.service import Character, IdentityProfile
from book_studio.shared.clock import utcnow
from book_studio.shared.errors import InvalidInputError

# Editorial guidelines each Kind brings to its guide, pages and review.
GUIDELINES: dict[str, str] = {
    "manga": (
        "Mangá: leitura da direita para a esquerda, preto e branco com retícula, "
        "ritmo de quadros cinematográfico, onomatopeias expressivas, expressões faciais "
        "exageradas nos momentos de emoção e ganchos ao fim de cada capítulo."
    ),
    "webtoon": (
        "Webtoon: leitura vertical em rolagem contínua, colorido, um quadro por bloco, "
        "respiros entre blocos para o tempo da cena, poucos balões por bloco e "
        "cliffhanger no último bloco do episódio."
    ),
    "comic": (
        "HQ ocidental: leitura da esquerda para a direita, colorida, grade de quadros "
        "clara, recordatórios curtos, diálogos enxutos e virada de página com suspense."
    ),
    "prose_book": (
        "Livro em prosa: capítulos com arco próprio, voz narrativa consistente, "
        "progressão clara do tema e coerência de nomes, fatos e linha do tempo."
    ),
    "workbook": (
        "Apostila: cada lição tem objetivo, explicação clara, exemplos resolvidos e "
        "exercícios graduais ao final, com gabarito no fim da lição; linguagem adequada ao "
        "nível do público e progressão do simples ao complexo."
    ),
    "gamebook": (
        "Livro-jogo: seções numeradas curtas em segunda pessoa; cada seção termina com "
        "escolhas no formato 'Se decidir X, vá para a seção N'; enigmas com solução justa, "
        "vários finais (bons e ruins) e nenhuma seção sem saída por engano."
    ),
    "tutorial": (
        "Tutorial: lista de materiais e pré-requisitos, etapas numeradas com uma ação por "
        "passo, dicas e erros comuns, resultado esperado ao fim de cada capítulo."
    ),
    "magazine": (
        "Revista: matérias com título forte, linha fina, abertura que fisga, intertítulos, "
        "citações em destaque e boxes; variedade de formatos (reportagem, entrevista, "
        "coluna, lista) em torno da pauta da edição."
    ),
    "picture_book": (
        "Livro ilustrado infantil: uma ilustração de página inteira por página, colorida, "
        "com o texto da história curto (1 a 3 frases) desenhado dentro da ilustração em "
        "área limpa, letra grande e legível; ritmo de virada de página e final acolhedor."
    ),
    "planner": (
        "Planner/diário: páginas limpas e funcionais, hierarquia clara, espaço de escrita "
        "generoso e perguntas de diário curtas, positivas e adequadas ao público."
    ),
    "papercraft": (
        "Papercraft: moldes com linhas de corte contínuas, dobras tracejadas e abas de cola, "
        "montagem possível por quem está no público indicado."
    ),
    "word_search": (
        "Caça-palavras: um tema por página, palavras do tema adequadas ao público, sem "
        "palavras repetidas no livro, grade legível, dificuldade progressiva e gabarito."
    ),
    "crossword": (
        "Palavras cruzadas: um tema por página, pistas claras e sem ambiguidade no nível do "
        "público, respostas grafadas corretamente, dificuldade progressiva e gabarito."
    ),
    "sudoku": (
        "Sudoku: grades com solução única, dificuldade progressiva (fácil a difícil) por "
        "seção, números grandes e legíveis, instruções curtas e gabarito."
    ),
    "maze": (
        "Labirintos: um tema visual por página, um único caminho da entrada à saída, "
        "complexidade progressiva, entrada e saída bem marcadas e gabarito."
    ),
    "dot_to_dot": (
        "Ligue os pontos: um desenho temático por página, números legíveis e bem espaçados, "
        "quantidade de pontos crescente ao longo do livro e figura reconhecível ao final."
    ),
    "cryptogram": (
        "Criptogramas: frases ou citações do tema, cifra consistente, dicas iniciais nas "
        "primeiras páginas, dificuldade progressiva e gabarito."
    ),
    "activity_book": (
        "Livro de atividades: mistura de passatempos em torno de um tema por seção, "
        "instruções curtas, variedade de atividades, dificuldade adequada ao público e "
        "gabarito sempre correto."
    ),
    "puzzles": (
        "Livro de passatempos: um tema claro por seção, vocabulário adequado ao público, "
        "dificuldade progressiva, instruções curtas e gabarito sempre correto."
    ),
}

# What one "beat" of the plan means for each Kind (the guide's structure).
BEAT_MEANING: dict[str, str] = {
    "manga": "atos da história (arcos de capítulo)",
    "webtoon": "atos da história (arcos de episódio)",
    "comic": "atos da história",
    "picture_book": "momentos da história (começo, meio, virada e final)",
    "prose_book": "atos da história ou partes do livro",
    "gamebook": "atos da aventura, com os caminhos e finais de cada um",
    "workbook": "módulos, cada um agrupando lições do mesmo tema",
    "tutorial": "partes do tutorial, do preparo ao resultado final",
    "magazine": "seções da edição, cada uma com suas matérias",
    "planner": "blocos do planner (períodos ou áreas da vida)",
    "papercraft": "blocos de modelos com o mesmo tema",
}

# Which guide parts each family of Kinds uses.
STORY_KINDS = frozenset({"manga", "webtoon", "comic", "picture_book", "prose_book", "gamebook"})


def guidelines_for(kind: str) -> str:
    if kind in GUIDELINES:
        return GUIDELINES[kind]
    return GUIDELINES["puzzles"]


def beat_meaning(kind: str) -> str:
    return BEAT_MEANING.get(kind, "blocos temáticos ('label' é o tema do bloco)")


class GuideCharacter(BaseModel):
    name: str = Field(default="", max_length=80)
    role: str = Field(default="", max_length=200)
    look: str = Field(default="", max_length=600)
    personality: str = Field(default="", max_length=400)


class GuideBeat(BaseModel):
    label: str = Field(default="", max_length=120)
    summary: str = Field(default="", max_length=800)
    pages: str = Field(default="", max_length=40)


class GuideBible(BaseModel):
    """The story guide document ("Conceito e regras"); stored as the identity bible."""

    title: str = Field(default="", max_length=200)
    logline: str = Field(default="", max_length=600)
    summary: str = Field(default="", max_length=3000)
    tone: str = Field(default="", max_length=300)
    moral: str = Field(default="", max_length=300)
    world_rules: list[str] = Field(default_factory=list, max_length=30)
    characters: list[GuideCharacter] = Field(default_factory=list, max_length=20)
    beats: list[GuideBeat] = Field(default_factory=list, max_length=40)
    locked: bool = False


def read_bible(identity: IdentityProfile) -> GuideBible | None:
    if not identity.bible:
        return None
    try:
        return GuideBible.model_validate(identity.bible)
    except ValueError:
        return None


def bible_context(bible: GuideBible | None) -> str:
    """The guide as prompt context for scripts, pages and reviews."""
    if bible is None:
        return ""
    lines: list[str] = []
    for label, value in (
        ("Logline", bible.logline),
        ("Resumo", bible.summary),
        ("Tom", bible.tone),
        ("Mensagem", bible.moral),
    ):
        if value.strip():
            lines.append(f"{label}: {value.strip()}")
    if bible.world_rules:
        lines.append("Regras do mundo: " + "; ".join(r for r in bible.world_rules if r.strip()))
    for c in bible.characters:
        bits = ", ".join(x for x in (c.role, c.look, c.personality) if x.strip())
        lines.append(f"Personagem {c.name}: {bits}")
    for b in bible.beats:
        where = f" (páginas {b.pages})" if b.pages.strip() else ""
        lines.append(f"Ato {b.label}{where}: {b.summary}")
    return "\n".join(lines)


def _brief_text(briefing: dict[str, Any] | None) -> str:
    if not briefing:
        return ""
    return json.dumps(briefing, ensure_ascii=False)


def generate_bible(
    *,
    kind: str,
    kind_label: str,
    title: str,
    language: str,
    briefing: dict[str, Any] | None,
    units: int,
    unit_label: str,
    with_cast: bool,
) -> GuideBible:
    """Writes the guide from the briefing following the Kind's guidelines."""
    if briefing is None:
        raise InvalidInputError("Preencha e salve o briefing antes de gerar o guia.")
    if not available_text_providers():
        raise InvalidInputError("Configure um provedor de texto para gerar o guia com IA.")
    shape: dict[str, Any] = {
        "title": "...",
        "logline": "...",
        "summary": "...",
        "tone": "...",
        "moral": "...",
        "world_rules": ["..."],
        "beats": [{"label": "...", "summary": "...", "pages": "1-3"}],
    }
    if with_cast:
        shape["characters"] = [{"name": "...", "role": "...", "look": "...", "personality": "..."}]
    instructions = (
        f"Você é editor-chefe de uma editora. Escreva o guia editorial de um(a) {kind_label} "
        "a partir do briefing, seguindo só as diretrizes desse tipo (não use convenções de "
        "outros formatos). Responda apenas com JSON válido neste formato: "
        f"{json.dumps(shape, ensure_ascii=False)}. "
        "Não repita o briefing literalmente: transforme-o em conceito, tom, regras e plano."
    )
    cast_line = (
        "Crie de 2 a 5 personagens recorrentes; 'look' descreve a aparência de forma "
        "visual e estável (roupa, cabelo, cores, proporções)."
        if with_cast
        else "Não crie personagens; use 'world_rules' para as regras editoriais do livro."
    )
    prompt = (
        f"Tipo: {kind_label}. Diretrizes do tipo: {guidelines_for(kind)}\n"
        f"Título provisório: {title}. Idioma: {language}.\n"
        f"Extensão: {units} {unit_label}. Divida o plano ('beats') em {beat_meaning(kind)}, "
        f"indicando o intervalo de {unit_label} de cada um.\n{cast_line}\n"
        f"Briefing (intenção e restrições do autor): {_brief_text(briefing)}"
    )
    try:
        data = extract_json_object(call_text_llm(instructions, prompt))
        return GuideBible.model_validate(_clean(data))
    except (LLMError, ValueError) as exc:
        raise InvalidInputError(f"Não foi possível escrever o guia: {exc}") from exc


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    out["world_rules"] = [str(r)[:300] for r in out.get("world_rules") or [] if str(r).strip()]
    out["characters"] = [c for c in out.get("characters") or [] if isinstance(c, dict)][:20]
    out["beats"] = [b for b in out.get("beats") or [] if isinstance(b, dict)][:40]
    for key in ("title", "logline", "summary", "tone", "moral"):
        out[key] = str(out.get(key) or "")
    for c in out["characters"]:
        for key in ("name", "role", "look", "personality"):
            c[key] = str(c.get(key) or "")[:600]
        c["name"] = c["name"][:80]
    for b in out["beats"]:
        for key in ("label", "summary", "pages"):
            b[key] = str(b.get(key) or "")
        b["pages"] = b["pages"][:40]
    out.pop("locked", None)
    return out


def character_description(c: GuideCharacter) -> str:
    return ". ".join(x.strip() for x in (c.role, c.look, c.personality) if x.strip())[:600]


def sync_cast(
    bible: GuideBible | None,
    existing: tuple[Character, ...],
    add: Callable[[str, str], Character],
) -> int:
    """Adds the guide's characters that the cast does not have yet; returns how many."""
    if bible is None:
        return 0
    names = {c.name.strip().lower() for c in existing}
    added = 0
    for c in bible.characters:
        name = c.name.strip()
        if name and name.lower() not in names:
            add(name, character_description(c))
            names.add(name.lower())
            added += 1
    return added


# -- uploads -------------------------------------------------------------------------
_MAX_UPLOAD = 15 * 1024 * 1024


async def read_image_upload(file: UploadFile) -> bytes:
    """Reads an uploaded PNG/JPEG/WEBP and returns it as PNG bytes."""
    data = await file.read(_MAX_UPLOAD + 1)
    if len(data) > _MAX_UPLOAD:
        raise InvalidInputError("Imagem grande demais (máx. 15 MB)")
    if not data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"RIFF")):
        raise InvalidInputError("Envie uma imagem PNG, JPEG ou WEBP")
    img = Image.open(io.BytesIO(data))
    img.load()
    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    return out.getvalue()


# -- AI review -----------------------------------------------------------------------
_MAX_SIDE = 1600


def review_png(data: bytes) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((_MAX_SIDE, _MAX_SIDE))
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def parse_check(raw: object) -> dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {
        "ok": bool(data.get("ok", False)),
        "notes": str(data.get("notes") or "").strip(),
    }
    if data.get("found"):
        out["found"] = str(data["found"]).strip()
    return out


def ask_review(
    instructions: str,
    prompt: str,
    keys: tuple[str, ...],
    *,
    image: bytes | None = None,
    references: Sequence[bytes] = (),
    revision_id: str | None = None,
) -> dict[str, Any]:
    """Asks the text model (with vision when ``image`` is given) for ok/notes checks."""
    if not available_text_providers():
        raise InvalidInputError("Configure um provedor de texto para a revisão por IA.")
    answer = call_text_llm(
        instructions,
        prompt,
        image=review_png(image) if image is not None else None,
        references=[review_png(r) for r in references],
    )
    parsed = extract_json_object(answer)
    checks = {key: parse_check(parsed.get(key)) for key in keys}
    return {
        "revision_id": revision_id,
        "checked_at": utcnow().isoformat(),
        **checks,
        "ok": all(bool(c["ok"]) for c in checks.values()),
    }


def review_instructions(keys: dict[str, str]) -> str:
    shape = {k: {"ok": True, "notes": ""} for k in keys}
    described = "; ".join(f"'{k}': {v}" for k, v in keys.items())
    return (
        "Você é revisor editorial. Avalie o material e responda apenas com JSON válido no "
        f"formato {json.dumps(shape)}. Critérios: {described}. "
        "Use ok=false só para problemas reais e descreva em 'notes', em português, o que "
        "corrigir de forma curta e acionável."
    )
