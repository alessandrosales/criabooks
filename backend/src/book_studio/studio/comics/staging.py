"""Pose guide: mannequins drawn by code that show the image model who stands where, and how.

The script names a pose and a place for each character only in the panels where the body matters.
The drawing goes along as a reference image; it steers the composition but cannot force it.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageDraw

Point = tuple[float, float]

_JOINTS = (
    "head", "neck", "hip",
    "elbow_front", "hand_front", "elbow_back", "hand_back",
    "knee_front", "foot_front", "knee_back", "foot_back",
)  # fmt: skip
_LEGS = ((0.05, 0.26), (0.06, 0.02), (-0.05, 0.26), (-0.06, 0.02))
_TORSO = ((0.0, 0.91), (0.0, 0.79), (0.0, 0.50))
_ARM_DOWN = ((-0.11, 0.64), (-0.12, 0.48))

# Joints in body heights, facing right: x grows forward, y grows up from the ground.
POSES: dict[str, tuple[Point, ...]] = {
    "standing": (*_TORSO, (0.11, 0.64), (0.12, 0.48), *_ARM_DOWN, *_LEGS),
    "walking": (
        *_TORSO, (0.11, 0.64), (0.21, 0.52), (-0.12, 0.64), (-0.17, 0.49),
        (0.13, 0.28), (0.20, 0.02), (-0.04, 0.26), (-0.22, 0.05),
    ),
    "running": (
        (0.16, 0.89), (0.11, 0.78), (0.0, 0.50), (0.24, 0.64), (0.36, 0.76),
        (-0.06, 0.64), (-0.17, 0.52), (0.21, 0.42), (0.24, 0.16), (-0.08, 0.27), (-0.34, 0.26),
    ),
    "jumping": (
        (0.04, 1.0), (0.02, 0.89), (0.0, 0.60), (0.19, 0.92), (0.26, 1.08),
        (-0.17, 0.92), (-0.24, 1.08), (0.17, 0.46), (0.08, 0.24), (-0.10, 0.38), (-0.26, 0.24),
    ),
    "sitting": (
        (0.0, 0.70), (-0.01, 0.58), (-0.03, 0.29), (0.10, 0.42), (0.22, 0.34),
        (-0.09, 0.43), (0.04, 0.32), (0.22, 0.29), (0.23, 0.02), (0.17, 0.27), (0.14, 0.02),
    ),
    "kneeling": (
        (0.02, 0.71), (0.0, 0.59), (-0.02, 0.30), (0.11, 0.45), (0.20, 0.34),
        (-0.10, 0.45), (-0.09, 0.30), (0.19, 0.28), (0.18, 0.02), (0.0, 0.03), (-0.25, 0.03),
    ),
    "crouching": (
        (0.14, 0.57), (0.08, 0.46), (-0.09, 0.22), (0.20, 0.32), (0.28, 0.18),
        (0.05, 0.28), (0.16, 0.14), (0.15, 0.27), (0.06, 0.02), (0.08, 0.24), (-0.03, 0.02),
    ),
    "pointing": (*_TORSO, (0.19, 0.76), (0.37, 0.80), *_ARM_DOWN, *_LEGS),
    "waving": (*_TORSO, (0.19, 0.80), (0.21, 0.99), *_ARM_DOWN, *_LEGS),
    "arms_up": (*_TORSO, (0.17, 0.88), (0.19, 1.07), (-0.17, 0.88), (-0.19, 1.07), *_LEGS),
    "reaching": (
        (0.17, 0.85), (0.11, 0.75), (0.0, 0.49), (0.28, 0.69), (0.44, 0.68),
        (0.22, 0.62), (0.38, 0.60), (0.13, 0.27), (0.13, 0.02), (-0.06, 0.26), (-0.20, 0.03),
    ),
    "punching": (
        (0.12, 0.87), (0.07, 0.76), (0.0, 0.47), (0.26, 0.76), (0.45, 0.77),
        (-0.07, 0.63), (0.06, 0.70), (0.18, 0.27), (0.20, 0.02), (-0.12, 0.26), (-0.28, 0.02),
    ),
    "lying": (
        (0.43, 0.08), (0.31, 0.07), (0.02, 0.07), (0.20, 0.04), (0.08, 0.03),
        (0.22, 0.12), (0.10, 0.14), (-0.22, 0.10), (-0.46, 0.04), (-0.22, 0.05), (-0.47, 0.03),
    ),
}  # fmt: skip

POSE_LABEL = {
    "standing": "em pé",
    "walking": "andando",
    "running": "correndo",
    "jumping": "pulando",
    "sitting": "sentado(a)",
    "kneeling": "ajoelhado(a)",
    "crouching": "agachado(a)",
    "pointing": "apontando",
    "waving": "acenando",
    "arms_up": "com os braços para cima",
    "reaching": "estendendo os braços",
    "punching": "dando um soco",
    "lying": "deitado(a)",
}

# Body height in relation to the panel; "near" is framed from the waist up.
DISTANCES = {"far": 0.5, "medium": 0.82, "near": 1.5}
_COLORS = (
    ("azul", (45, 105, 215)),
    ("laranja", (235, 125, 25)),
    ("verde", (35, 150, 80)),
    ("roxo", (135, 70, 185)),
)


@dataclass(frozen=True, slots=True)
class Figure:
    name: str
    pose: str
    x: float  # 0 = left edge of the panel, 1 = right edge
    facing_left: bool
    distance: str


SCRIPT_RULES = (
    " Encenação: o campo 'staging' é opcional. Use só nos painéis em que a pose ou a posição dos "
    "corpos importa (ação, interação, corpo inteiro); em closes, cenas calmas ou sem "
    "personagens, deixe []. Formato: "
    '[{"character": "Nome", "pose": "running", "x": 0.3, "facing": "right", '
    '"distance": "medium"}], com no máximo 4 personagens. '
    f"pose: {', '.join(POSES)}. x: 0 é a esquerda do painel e 1 é a direita. "
    f"facing: left ou right. distance: {', '.join(DISTANCES)}. "
    "A encenação deve bater com o 'prompt'."
)


def parse(raw: object, scene: str) -> dict[str, Any] | None:
    """Valid staging from the script, tied to the ``scene`` text it was written for."""
    figures = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict) or item.get("pose") not in POSES:
            continue
        name = str(item.get("character") or "").strip()[:80]
        try:
            x = min(1.0, max(0.0, float(item.get("x", 0.5))))
        except (TypeError, ValueError):
            x = 0.5
        distance = item.get("distance")
        if name:
            figures.append(
                {
                    "character": name,
                    "pose": item["pose"],
                    "x": x,
                    "facing": "left" if item.get("facing") == "left" else "right",
                    "distance": distance if distance in DISTANCES else "medium",
                }
            )
    return {"scene": scene, "figures": figures[: len(_COLORS)]} if figures else None


def figures_of(panel: dict[str, Any]) -> list[Figure]:
    """Figures of a panel; none when the scene was rewritten after the staging."""
    staging = panel.get("staging")
    if not isinstance(staging, dict) or staging.get("scene") != panel.get("prompt"):
        return []
    valid = parse(staging.get("figures"), "")
    return [
        Figure(f["character"], f["pose"], f["x"], f["facing"] == "left", f["distance"])
        for f in (valid or {}).get("figures", [])
    ]


def describe(figures: Sequence[Figure]) -> str:
    """Who each mannequin is, for the panel prompt."""
    lines = [
        f"boneco {color} = {f.name}, {POSE_LABEL[f.pose]}, de frente para a "
        f"{'esquerda' if f.facing_left else 'direita'}"
        for f, (color, _rgb) in zip(figures, _COLORS, strict=False)
    ]
    return "Encenação (siga o guia de pose): " + "; ".join(lines) + "."


def render(
    figures: Sequence[Figure], canvas: tuple[int, int], panel_size: tuple[int, int]
) -> bytes:
    """PNG of ``canvas`` with the mannequins inside the area that survives the panel's crop."""
    width, height = canvas
    ratio = panel_size[0] / panel_size[1]
    safe_w, safe_h = min(width, height * ratio), min(height, width / ratio)
    left, top = (width - safe_w) / 2, (height - safe_h) / 2
    img = Image.new("RGB", canvas, "white")
    draw = ImageDraw.Draw(img)
    # Whoever is farther goes behind.
    order = sorted(zip(figures, _COLORS, strict=False), key=lambda fc: DISTANCES[fc[0].distance])
    for figure, (_label, rgb) in order:
        body = DISTANCES[figure.distance] * safe_h
        ground = top + safe_h * 0.95
        if figure.distance == "near":  # the head stays in the panel, the legs leave it
            head_top = max(y for _x, y in POSES[figure.pose]) + 0.09
            ground = top + safe_h * 0.06 + head_top * body
        x = _inside(figure, body, safe_w)
        _mannequin(draw, figure, (left + x, ground), body, rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _inside(figure: Figure, body: float, width: float) -> float:
    """Figure's x in pixels, moved just enough for the whole body to fit in ``width``."""
    side = -1 if figure.facing_left else 1
    reach = [side * x * body for x, _y in POSES[figure.pose]]
    margin = body * 0.12  # head and limb thickness
    low, high = margin - min(reach), width - margin - max(reach)
    return width / 2 if low > high else min(high, max(low, figure.x * width))


def _mannequin(
    draw: ImageDraw.ImageDraw,
    figure: Figure,
    origin: Point,
    body: float,
    rgb: tuple[int, int, int],
) -> None:
    side = -1 if figure.facing_left else 1
    at = {
        joint: (origin[0] + side * x * body, origin[1] - y * body)
        for joint, (x, y) in zip(_JOINTS, POSES[figure.pose], strict=True)
    }
    light = tuple((c + 255) // 2 for c in rgb)
    thick = max(6, int(body * 0.055))

    def limb(color: tuple[int, ...], width: int, *joints: str) -> None:
        points = [at[j] for j in joints]
        draw.line(points, fill=color, width=width)
        for x, y in points:
            r = width / 2
            draw.ellipse((x - r, y - r, x + r, y + r), fill=color)

    limb(light, thick, "neck", "elbow_back", "hand_back")
    limb(light, thick, "hip", "knee_back", "foot_back")
    limb(rgb, int(thick * 1.7), "neck", "hip")
    limb(rgb, thick, "hip", "knee_front", "foot_front")
    limb(rgb, thick, "neck", "elbow_front", "hand_front")
    hx, hy = at["head"]
    r = body * 0.075
    draw.polygon(  # the nose shows where the head is turned
        [
            (hx + side * r * 1.5, hy),
            (hx + side * r * 0.7, hy - r * 0.5),
            (hx + side * r * 0.7, hy + r * 0.5),
        ],
        fill=rgb,
    )
    draw.ellipse((hx - r, hy - r, hx + r, hy + r), fill=rgb)
