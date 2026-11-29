"""Cryptogram Kind (Fase 4): Aristocrat monoalphabetic cipher with derangement guarantee."""

from __future__ import annotations

import random
import string
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel, Field

from book_studio.kinds.domain.kind import (
    GUIDED_STAGES,
    GeneratorSource,
    KindDescriptor,
    ValidationIssue,
)
from book_studio.kinds.domain.matter_settings import BookMatterSettings
from book_studio.kinds.plugins._puzzles.dictionary import strip_accents_text

CURATED_QUOTES_PT: tuple[tuple[str, str], ...] = (
    ("A persistencia realiza o impossivel.", "Proverbio popular"),
    ("Quem le vive mil vidas antes de partir.", "Sobre leitura"),
    ("Pequenos passos constantes levam longe.", "Sabedoria diaria"),
    ("A curiosidade abre portas que o medo fecha.", "Sobre aprender"),
    ("Cada pagina em branco e um novo comeco.", "Sobre escrita"),
    ("O silencio tambem faz parte da musica.", "Sobre arte"),
    ("A criatividade nasce quando ligamos ideias simples.", "Sobre criar"),
    ("Quem planta cuidado colhe tranquilidade.", "Proverbio popular"),
    ("O tempo bem vivido nao deixa pressa.", "Reflexao"),
    ("A imaginacao viaja sem precisar de malas.", "Sobre livros"),
    ("Observar com calma revela detalhes escondidos.", "Sobre atencao"),
    ("Bons habitos constroem grandes resultados.", "Disciplina"),
)


class CryptogramBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Sabedoria", "Leitura", "Criatividade"],
        min_length=1,
        title="Temas das frases",
        description="Um tema por linha.",
    )
    audience: str = Field(default="adultos", min_length=3, title="Público")
    puzzle_count: int = Field(default=30, ge=1, le=200, title="Quantidade de criptogramas")


class _CryptogramSettingsBase(BaseModel):
    hint_letters: int = Field(default=2, ge=0, le=5, title="Letras reveladas como dica")
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")


class CryptogramSettings(BookMatterSettings, _CryptogramSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class CryptogramPuzzle(BaseModel):
    seed: int
    plaintext: str
    ciphertext: str
    attribution: str
    cipher_map: dict[str, str]  # plain -> cipher
    hints: dict[str, str]  # cipher -> plain revealed


@dataclass(frozen=True)
class CryptogramValidation:
    ok: bool
    issues: list[str]


def _derangement(rng: random.Random) -> dict[str, str]:
    """Builds a random bijection A..Z -> A..Z where no letter maps to itself."""
    letters = list(string.ascii_uppercase)
    shuffled = letters[:]
    while True:
        rng.shuffle(shuffled)
        if all(a != b for a, b in zip(letters, shuffled, strict=True)):
            return dict(zip(letters, shuffled, strict=True))


def generate_cryptogram(
    *,
    seed: int = 1,
    hint_letters: int = 2,
    quote: str | None = None,
    attribution: str = "",
) -> CryptogramPuzzle:
    """Generates a deterministic Aristocrat cryptogram preserving spaces and punctuation."""
    rng = random.Random(seed)
    if quote is None:
        picked, attr = CURATED_QUOTES_PT[seed % len(CURATED_QUOTES_PT)]
        quote = picked
        attribution = attribution or attr

    plain = strip_accents_text(quote).upper()
    mapping = _derangement(rng)
    cipher = "".join(mapping.get(ch, ch) for ch in plain)

    used_plain = sorted({ch for ch in plain if ch in mapping})
    rng.shuffle(used_plain)
    revealed_plain = used_plain[: max(0, min(hint_letters, len(used_plain)))]
    hints = {mapping[p]: p for p in revealed_plain}

    return CryptogramPuzzle(
        seed=seed,
        plaintext=plain,
        ciphertext=cipher,
        attribution=attribution,
        cipher_map=mapping,
        hints=hints,
    )


def validate_cryptogram(puzzle: CryptogramPuzzle) -> CryptogramValidation:
    """Checks ADR/spec rule: no letter maps to itself and cipher matches plaintext."""
    issues: list[str] = []
    for k, v in puzzle.cipher_map.items():
        if k == v:
            issues.append(f"Letra '{k}' cifrada para si mesma.")
            break
    expected = "".join(puzzle.cipher_map.get(ch, ch) for ch in puzzle.plaintext)
    if expected != puzzle.ciphertext:
        issues.append("Texto cifrado não corresponde ao mapa de substituição.")
    return CryptogramValidation(ok=not issues, issues=issues)


class CryptogramKind:
    descriptor = KindDescriptor(
        key="cryptogram",
        label="Criptograma",
        description="Frases cifradas por substituição com dicas e gabarito automático.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.PROCEDURAL, GeneratorSource.LLM_TEXT),
    )
    briefing_schema = CryptogramBriefing
    settings_schema = CryptogramSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
