"""Positions and directions, as plain lists of numbers."""

from __future__ import annotations

import math

MIN_STEP = 1e-3


def position_of(state: dict) -> list[float] | None:
    value = state.get("player.position")
    if isinstance(value, list) and len(value) in (2, 3):
        return [float(v) for v in value]
    axes = [state.get(f"player.{a}") for a in ("x", "y", "z")]
    if axes[0] is None or axes[1] is None:
        return None
    return [float(a) for a in axes if a is not None]


def sub(a: list[float], b: list[float]) -> list[float]:
    return [x - y for x, y in zip(a, b)]


def norm(v: list[float]) -> float:
    return math.sqrt(sum(x * x for x in v))


def unit(v: list[float]) -> list[float]:
    length = norm(v)
    return [x / length for x in v] if length > MIN_STEP else [0.0] * len(v)


def dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))
