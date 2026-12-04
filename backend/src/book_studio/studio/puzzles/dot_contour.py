"""Silhouette -> numbered dots: deterministic contour extraction for dot-to-dot pages."""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np
from PIL import Image

MIN_SPACING = 0.03  # normalized units; dots closer than this collide with their numerals
_DENSE = 3000


class ContourError(ValueError):
    """The silhouette is unusable (empty, fragmented, too small)."""


def silhouette_prompt(subject: str, audience: str, style: str = "") -> str:
    parts = [
        f"A single {subject}, entire body visible in one clear full-body pose "
        "(side view or three-quarter view).",
        "Render it as a SOLID FILLED PURE BLACK silhouette on a pure white background, like a "
        "cut-out stencil: no outline-only drawing, no interior detail, no gray, no shading.",
        "Every leg, paw, tail, ear, beak, fin and horn must be fully visible, separated from "
        "the others where anatomy allows, and clearly readable in the outline. Do not crop any "
        "limb and do not hide limbs behind the body.",
        "Centered, occupying about 80% of the frame, with generous white margins.",
        "No ground, no shadow, no props, no background elements, no text, no numbers, no dots.",
        f"Friendly, recognizable shape suited for: {audience}.",
    ]
    if style:
        parts.append(f"Style notes: {style}.")
    return " ".join(parts)


def _mask(img: Image.Image) -> np.ndarray:
    gray = np.array(img.convert("L"))
    _, m = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    k = max(3, int(min(gray.shape) * 0.012)) | 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    return m


def _resample(contour: np.ndarray, n: int) -> np.ndarray:
    pts = contour.reshape(-1, 2).astype(np.float64)
    closed = np.vstack([pts, pts[:1]])
    seg = np.hypot(*np.diff(closed, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, cum[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, cum, closed[:, 0]), np.interp(t, cum, closed[:, 1])])


def _smooth(pts: np.ndarray, w: int) -> np.ndarray:
    out = np.empty_like(pts)
    for d in range(2):
        padded = np.concatenate([pts[-w:, d], pts[:, d], pts[:w, d]])
        out[:, d] = np.convolve(padded, np.ones(2 * w + 1) / (2 * w + 1), mode="valid")
    return out


def _curvature(pts: np.ndarray, span: int) -> np.ndarray:
    a = np.roll(pts, span, axis=0) - pts
    b = np.roll(pts, -span, axis=0) - pts
    cross = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
    dot = (a * b).sum(axis=1)
    ang = np.arctan2(cross, dot)  # pi when straight, smaller when sharp
    turn: np.ndarray = math.pi - ang
    return turn


def _circ_gap(i: int, j: int, n: int) -> int:
    d = abs(i - j) % n
    return min(d, n - d)


def _select(pts: np.ndarray, count: int) -> list[int]:
    n = len(pts)
    curv = _curvature(pts, max(3, n // 120))
    peaks = [
        i
        for i in range(n)
        if curv[i] > 0.35 and all(curv[i] >= curv[(i + k) % n] for k in range(-12, 13))
    ]
    peaks.sort(key=lambda i: -curv[i])
    spacing = max(2, n // (count * 2))
    chosen: list[int] = []
    for i in peaks:
        if len(chosen) >= int(count * 0.55):
            break
        if all(_circ_gap(i, j, n) >= spacing for j in chosen):
            chosen.append(i)
    if not chosen:
        chosen = [0]
    chosen.sort()
    # Fill: split the largest arc gap until `count` dots are placed.
    while len(chosen) < count:
        gaps = [(chosen[(k + 1) % len(chosen)] - chosen[k]) % n or n for k in range(len(chosen))]
        k = max(range(len(gaps)), key=gaps.__getitem__)
        if gaps[k] < 2:
            break
        chosen.append((chosen[k] + gaps[k] // 2) % n)
        chosen.sort()
    return chosen


def extract_dots(img: Image.Image, count: int) -> dict[str, Any]:
    """Returns a DotToDotPuzzle-shaped dict (points normalized to a 0-1 square, aspect kept)."""
    mask = _mask(img)
    h, w = mask.shape
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnts = sorted(cnts, key=cv2.contourArea, reverse=True)
    if not cnts or cv2.contourArea(cnts[0]) < 0.03 * w * h:
        raise ContourError("silhueta muito pequena ou ausente")
    if len(cnts) > 1 and cv2.contourArea(cnts[1]) > 0.06 * cv2.contourArea(cnts[0]):
        raise ContourError("silhueta fragmentada (partes desconectadas)")
    _x, _y, bw, bh = cv2.boundingRect(cnts[0])
    if bw > 0.98 * w or bh > 0.98 * h:
        raise ContourError("silhueta cortada nas bordas")

    dense = _smooth(_resample(cnts[0], _DENSE), 4)
    idx = _select(dense, count)
    sel = dense[idx]

    # Normalize into the unit square keeping aspect ratio, centered.
    xs, ys = dense[:, 0], dense[:, 1]
    scale = max(xs.max() - xs.min(), ys.max() - ys.min())
    nx = (sel[:, 0] - xs.min()) / scale + (1 - (xs.max() - xs.min()) / scale) / 2
    ny = (sel[:, 1] - ys.min()) / scale + (1 - (ys.max() - ys.min()) / scale) / 2
    pts = np.column_stack([nx, ny])

    # Clockwise on screen (y down => positive shoelace area), starting at the top-most dot.
    area = 0.5 * float(
        np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
    )
    if area < 0:
        pts = pts[::-1]
    start = int(np.argmin(pts[:, 1]))
    pts = np.roll(pts, -start, axis=0)

    d = np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1))
    np.fill_diagonal(d, 9)
    if len(pts) != count or d.min() < MIN_SPACING * 0.5:
        raise ContourError("pontos insuficientes ou muito próximos")
    return {
        "shape": "silhueta",
        "seed": 0,
        "closed": True,
        "points": [
            {"index": i + 1, "x": round(float(px), 5), "y": round(float(py), 5)}
            for i, (px, py) in enumerate(pts)
        ],
    }
