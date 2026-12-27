"""How much sky every point of a model sees."""

from __future__ import annotations

import math

import numpy as np
from model_skin import Surface


def sky(surfaces: list[Surface], cell: float) -> list:
    """For every point of every surface, the share of the space around it that is open."""
    points = [np.asarray(s.points, np.float32) for s in surfaces]
    low = np.concatenate(points).min(0) - 0.3
    shape = np.ceil((np.concatenate(points).max(0) + 0.3 - low) / cell).astype(int)
    full = np.zeros(shape, bool)
    for s, p in zip(surfaces, points):
        tris = np.array([[i for i, _ in t] for t in s.triangles()])
        for a, b in (
            (0, 0),
            (0.5, 0),
            (0, 0.5),
            (0.5, 0.5),
            (0.33, 0.33),
            (1, 0),
            (0, 1),
            (0.25, 0.25),
            (0.75, 0.1),
            (0.1, 0.75),
        ):
            spot = p[tris[:, 0]] * (1 - a - b) + p[tris[:, 1]] * a + p[tris[:, 2]] * b
            at = ((spot - low) / cell).astype(int)
            full[at[:, 0], at[:, 1], at[:, 2]] = True
    k = np.arange(48) + 0.5
    polar, turn = np.arccos(1 - 2 * k / 48), math.pi * (1 + 5**0.5) * k
    ways = np.stack([np.sin(polar) * np.cos(turn), np.cos(polar), np.sin(polar) * np.sin(turn)], 1)
    out = []
    for s, p in zip(surfaces, points):
        n = np.asarray(getattr(s, "bends", None) or s.normals(), np.float32)
        light, total = np.zeros(len(p)), np.zeros(len(p))
        for way in ways.astype(np.float32):
            face = n @ way
            use = face > 0.05
            clear = np.ones(len(p), bool)
            for far in np.array([2.2, 3.4, 5, 7, 10, 14, 20]) * cell:
                at = ((p + n * cell * 1.2 + way * far - low) / cell).astype(int)
                at = np.clip(at, 0, shape - 1)
                clear &= ~full[at[:, 0], at[:, 1], at[:, 2]]
            light += np.where(use & clear, face, 0)
            total += np.where(use, face, 0)
        out.append(light / np.maximum(total, 1e-6))
    return out
