"""Dot-to-dot (Ligar pontos) Kind (Fase 4): contour sampling with non-overlapping numbered dots."""

from __future__ import annotations

import math
import random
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
from book_studio.kinds.plugins._illustrated.identity import PROVIDER_MODEL_EXTRA
from book_studio.kinds.plugins.manga.kind import ComicProvider


class DotToDotBriefing(BaseModel):
    themes: list[str] = Field(
        default_factory=lambda: ["Estrela", "Casa", "Barco", "Foguete", "Flor"],
        min_length=1,
        title="Formas ou temas",
        description="Um item por linha.",
    )
    audience: str = Field(default="crianças", min_length=3, title="Público")
    puzzle_count: int = Field(default=24, ge=1, le=200, title="Quantidade de páginas")


class _DotToDotSettingsBase(BaseModel):
    dot_count: int = Field(default=24, ge=8, le=80, title="Pontos por desenho")
    seed: int | None = Field(default=None, title="Seed", description="Vazio = aleatória.")
    answer_key: bool = Field(default=True, title="Incluir gabarito")
    provider: ComicProvider = Field(
        default=ComicProvider.AUTO,
        title="Provedor de imagem",
        json_schema_extra={
            "x-enum-labels": {
                "": "Automático",
                "codex": "ChatGPT (assinatura)",
                "openai": "OpenAI (API)",
                "gemini": "Gemini (API)",
            }
        },
    )
    model: str = Field(
        default="",
        max_length=80,
        title="Modelo",
        description="Vazio = padrão do provedor.",
        json_schema_extra=dict(PROVIDER_MODEL_EXTRA),
    )
    style_prompt: str = Field(
        default="",
        max_length=2000,
        title="Notas de estilo",
        json_schema_extra={"x-ui-widget": "textarea"},
    )


class DotToDotSettings(BookMatterSettings, _DotToDotSettingsBase):
    """The Kind's own settings followed by the shared publishing data."""


class DotPoint(BaseModel):
    index: int
    x: float  # normalized 0.1..0.9
    y: float  # normalized 0.1..0.9


class DotToDotPuzzle(BaseModel):
    shape: str
    seed: int
    points: list[DotPoint]
    closed: bool = True


@dataclass(frozen=True)
class DotToDotValidation:
    ok: bool
    issues: list[str]


def _sample_polyline(vertices: list[tuple[float, float]], count: int) -> list[tuple[float, float]]:
    """Resamples a closed polygon perimeter into ``count`` evenly-spaced points."""
    pts = [*vertices, vertices[0]]
    segs = [
        math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
        for i in range(len(vertices))
    ]
    total = sum(segs) or 1.0
    step = total / count
    out: list[tuple[float, float]] = []
    for k in range(count):
        target = k * step
        acc = 0.0
        for i, seg_len in enumerate(segs):
            if acc + seg_len >= target or i == len(segs) - 1:
                t = (target - acc) / max(seg_len, 1e-6)
                t = max(0.0, min(1.0, t))
                x = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
                y = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
                out.append((round(x, 4), round(y, 4)))
                break
            acc += seg_len
    return out


_SHAPES: dict[str, list[tuple[float, float]]] = {
    "estrela": [
        (0.5, 0.12),
        (0.61, 0.38),
        (0.88, 0.38),
        (0.66, 0.55),
        (0.74, 0.85),
        (0.5, 0.67),
        (0.26, 0.85),
        (0.34, 0.55),
        (0.12, 0.38),
        (0.39, 0.38),
    ],
    "casa": [
        (0.2, 0.48),
        (0.5, 0.16),
        (0.8, 0.48),
        (0.8, 0.86),
        (0.2, 0.86),
    ],
    "barco": [
        (0.15, 0.64),
        (0.48, 0.64),
        (0.48, 0.18),
        (0.78, 0.58),
        (0.52, 0.58),
        (0.52, 0.64),
        (0.86, 0.64),
        (0.74, 0.84),
        (0.26, 0.84),
    ],
    "foguete": [
        (0.5, 0.12),
        (0.66, 0.34),
        (0.66, 0.66),
        (0.82, 0.82),
        (0.62, 0.78),
        (0.5, 0.88),
        (0.38, 0.78),
        (0.18, 0.82),
        (0.34, 0.66),
        (0.34, 0.34),
    ],
    "coroa": [
        (0.16, 0.78),
        (0.16, 0.34),
        (0.35, 0.54),
        (0.5, 0.22),
        (0.65, 0.54),
        (0.84, 0.34),
        (0.84, 0.78),
    ],
    "peixe": [
        (0.14, 0.5),
        (0.32, 0.28),
        (0.58, 0.28),
        (0.74, 0.46),
        (0.88, 0.28),
        (0.84, 0.5),
        (0.88, 0.72),
        (0.74, 0.54),
        (0.58, 0.72),
        (0.32, 0.72),
    ],
    "arvore": [
        (0.5, 0.12),
        (0.72, 0.42),
        (0.62, 0.42),
        (0.8, 0.68),
        (0.58, 0.68),
        (0.58, 0.88),
        (0.42, 0.88),
        (0.42, 0.68),
        (0.2, 0.68),
        (0.38, 0.42),
        (0.28, 0.42),
    ],
    "diamante": [
        (0.3, 0.22),
        (0.7, 0.22),
        (0.86, 0.44),
        (0.5, 0.86),
        (0.14, 0.44),
    ],
    "coracao": [
        (0.5, 0.84),
        (0.16, 0.52),
        (0.16, 0.30),
        (0.32, 0.18),
        (0.5, 0.32),
        (0.68, 0.18),
        (0.84, 0.30),
        (0.84, 0.52),
    ],
    "borboleta": [
        (0.5, 0.32),
        (0.74, 0.16),
        (0.88, 0.38),
        (0.66, 0.54),
        (0.82, 0.74),
        (0.58, 0.84),
        (0.5, 0.68),
        (0.42, 0.84),
        (0.18, 0.74),
        (0.34, 0.54),
        (0.12, 0.38),
        (0.26, 0.16),
    ],
    "gato": [
        (0.26, 0.22),
        (0.38, 0.36),
        (0.62, 0.36),
        (0.74, 0.22),
        (0.78, 0.52),
        (0.86, 0.76),
        (0.74, 0.86),
        (0.26, 0.86),
        (0.14, 0.76),
        (0.22, 0.52),
    ],
    "passaro": [
        (0.14, 0.52),
        (0.34, 0.36),
        (0.54, 0.20),
        (0.68, 0.38),
        (0.86, 0.42),
        (0.72, 0.54),
        (0.78, 0.76),
        (0.50, 0.76),
        (0.32, 0.68),
    ],
    "nuvem": [
        (0.22, 0.72),
        (0.14, 0.58),
        (0.24, 0.42),
        (0.38, 0.28),
        (0.58, 0.28),
        (0.72, 0.40),
        (0.86, 0.50),
        (0.82, 0.72),
    ],
    "lua": [
        (0.64, 0.14),
        (0.36, 0.22),
        (0.18, 0.46),
        (0.24, 0.74),
        (0.50, 0.86),
        (0.76, 0.76),
        (0.52, 0.68),
        (0.42, 0.48),
        (0.52, 0.28),
    ],
    "folha": [
        (0.50, 0.12),
        (0.76, 0.36),
        (0.78, 0.62),
        (0.56, 0.80),
        (0.50, 0.90),
        (0.44, 0.80),
        (0.22, 0.62),
        (0.24, 0.36),
    ],
    "flor": [
        (0.50, 0.14),
        (0.62, 0.30),
        (0.84, 0.28),
        (0.74, 0.50),
        (0.84, 0.72),
        (0.62, 0.70),
        (0.50, 0.86),
        (0.38, 0.70),
        (0.16, 0.72),
        (0.26, 0.50),
        (0.16, 0.28),
        (0.38, 0.30),
    ],
    "castelo": [
        (0.16, 0.84),
        (0.16, 0.28),
        (0.28, 0.28),
        (0.28, 0.42),
        (0.42, 0.42),
        (0.42, 0.20),
        (0.58, 0.20),
        (0.58, 0.42),
        (0.72, 0.42),
        (0.72, 0.28),
        (0.84, 0.28),
        (0.84, 0.84),
    ],
    "dinossauro": [
        (0.16, 0.82),
        (0.22, 0.56),
        (0.36, 0.46),
        (0.52, 0.20),
        (0.72, 0.18),
        (0.74, 0.32),
        (0.60, 0.36),
        (0.64, 0.60),
        (0.84, 0.76),
        (0.64, 0.82),
        (0.46, 0.74),
        (0.36, 0.84),
    ],
    "baleia": [
        (0.14, 0.56),
        (0.24, 0.34),
        (0.54, 0.30),
        (0.70, 0.48),
        (0.84, 0.32),
        (0.88, 0.46),
        (0.78, 0.60),
        (0.86, 0.72),
        (0.68, 0.70),
        (0.44, 0.76),
        (0.20, 0.72),
    ],
    "carro": [
        (0.14, 0.74),
        (0.16, 0.52),
        (0.30, 0.50),
        (0.38, 0.32),
        (0.66, 0.32),
        (0.74, 0.50),
        (0.86, 0.54),
        (0.86, 0.74),
    ],
    "aviao": [
        (0.50, 0.12),
        (0.58, 0.36),
        (0.88, 0.54),
        (0.86, 0.62),
        (0.58, 0.54),
        (0.56, 0.74),
        (0.70, 0.84),
        (0.50, 0.80),
        (0.30, 0.84),
        (0.44, 0.74),
        (0.42, 0.54),
        (0.14, 0.62),
        (0.12, 0.54),
        (0.42, 0.36),
    ],
    "guarda_chuva": [
        (0.14, 0.50),
        (0.24, 0.28),
        (0.50, 0.18),
        (0.76, 0.28),
        (0.86, 0.50),
        (0.68, 0.46),
        (0.54, 0.50),
        (0.54, 0.82),
        (0.42, 0.86),
        (0.38, 0.78),
        (0.46, 0.78),
        (0.46, 0.50),
        (0.32, 0.46),
    ],
    "cogumelo": [
        (0.16, 0.52),
        (0.24, 0.26),
        (0.50, 0.16),
        (0.76, 0.26),
        (0.84, 0.52),
        (0.62, 0.52),
        (0.66, 0.84),
        (0.34, 0.84),
        (0.38, 0.52),
    ],
    "sino": [
        (0.44, 0.16),
        (0.56, 0.16),
        (0.72, 0.32),
        (0.78, 0.64),
        (0.86, 0.76),
        (0.60, 0.76),
        (0.50, 0.86),
        (0.40, 0.76),
        (0.14, 0.76),
        (0.22, 0.64),
        (0.28, 0.32),
    ],
}


def _procedural_contour(seed: int, variant: int) -> list[tuple[float, float]]:
    """Synthesizes a unique closed symmetric contour when all named shapes are already used."""
    rng = random.Random(seed * 9973 + variant * 131)
    lobes = 3 + (variant % 6)
    amp = 0.08 + ((variant // 6) % 4) * 0.035
    phase = rng.uniform(0.0, math.pi)
    steps = 36
    vertices: list[tuple[float, float]] = []
    for i in range(steps):
        theta = 2 * math.pi * i / steps
        r = 0.31 + amp * math.cos(lobes * theta + phase) + 0.03 * math.sin((lobes + 2) * theta)
        x = max(0.12, min(0.88, 0.5 + r * math.cos(theta)))
        y = max(0.12, min(0.88, 0.5 + r * math.sin(theta)))
        vertices.append((round(x, 4), round(y, 4)))
    return vertices


def generate_dot_to_dot(
    *,
    dot_count: int = 24,
    seed: int = 1,
    theme: str = "",
    exclude_shapes: Sequence[str] | set[str] | None = None,
) -> DotToDotPuzzle:
    """Generates a deterministic dot-to-dot contour with evenly spaced, non-repeating shapes."""
    rng = random.Random(seed)
    excluded = set(exclude_shapes or ())
    shape_names = sorted(_SHAPES.keys())
    available = [name for name in shape_names if name not in excluded]
    norm_theme = theme.strip().lower()
    chosen = next((name for name in available if name in norm_theme), None)
    if chosen is None and available:
        chosen = available[rng.randrange(len(available))]

    if chosen is not None:
        vertices = _SHAPES[chosen]
    else:
        variant = len(excluded) + 1
        while f"forma_{variant}" in excluded:
            variant += 1
        chosen = f"forma_{variant}"
        vertices = _procedural_contour(seed, variant)

    sampled = _sample_polyline(vertices, dot_count)
    # Deterministic starting rotation so contours feel fresh
    offset = rng.randrange(len(sampled))
    rotated = sampled[offset:] + sampled[:offset]
    points = [DotPoint(index=i + 1, x=x, y=y) for i, (x, y) in enumerate(rotated)]
    return DotToDotPuzzle(shape=chosen, seed=seed, points=points, closed=True)


def validate_dot_to_dot(puzzle: DotToDotPuzzle) -> DotToDotValidation:
    """Checks that no two numbered points overlap too closely."""
    issues: list[str] = []
    min_dist = 0.025
    pts = puzzle.points
    if len(pts) < 6:
        issues.append("O desenho precisa de pelo menos 6 pontos.")
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y) < min_dist:
                issues.append(f"Pontos {pts[i].index} e {pts[j].index} estão próximos demais.")
                return DotToDotValidation(ok=False, issues=issues)
    return DotToDotValidation(ok=not issues, issues=issues)


class DotToDotKind:
    descriptor = KindDescriptor(
        key="dot_to_dot",
        label="Ligar pontos",
        description="Contornos numerados sem sobreposição com gabarito automático.",
        stages=GUIDED_STAGES,
        sources=(GeneratorSource.AI_IMAGE, GeneratorSource.LLM_TEXT, GeneratorSource.PROCEDURAL),
    )
    briefing_schema = DotToDotBriefing
    settings_schema = DotToDotSettings

    def validate_briefing(self, briefing: BaseModel) -> Sequence[ValidationIssue]:
        return []
