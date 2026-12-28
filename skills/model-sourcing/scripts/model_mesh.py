"""Triangles with a palette colour, and the skeleton that moves them."""

from __future__ import annotations

import itertools
import math

from model_math import add, cross, dot, mul, norm, sub

RING_SIDES = 8        # low-poly look; common practice for stylised characters


class Mesh:
    """Triangles with a palette colour and up to two joints per vertex."""

    def __init__(self) -> None:
        self.tris: list[tuple] = []  # (p0, p1, p2, colour, (w0, w1, w2)) w = ((j, w), (j, w))

    def tri(self, a, b, c, colour, weights, outward) -> None:
        normal = cross(sub(b, a), sub(c, a))
        centre = mul(add(add(a, b), c), 1 / 3)
        if dot(normal, sub(centre, outward)) < 0:
            a, b = b, a
            weights = (weights[1], weights[0], weights[2])
        self.tris.append((a, b, c, colour, weights))

    def tube(self, rings, colour, cap_start=True, cap_end=True) -> None:
        """rings: list of (centre, (rx, rz), ((joint, w), (joint, w))) along a path."""
        loops = []
        for index, (centre, (rx, rz), weight) in enumerate(rings):
            ahead = rings[min(index + 1, len(rings) - 1)][0]
            behind = rings[max(index - 1, 0)][0]
            direction = norm(sub(ahead, behind))
            side = (1.0, 0.0, 0.0) if abs(direction[0]) < 0.9 else (0.0, 0.0, 1.0)
            u = norm(sub(side, mul(direction, dot(side, direction))))
            v = cross(direction, u)
            loop = [add(centre, add(mul(u, rx * math.cos(a)), mul(v, rz * math.sin(a))))
                    for a in (2 * math.pi * k / RING_SIDES for k in range(RING_SIDES))]
            loops.append((loop, weight, centre))
        for (ring_a, wa, ca), (ring_b, wb, cb) in itertools.pairwise(loops):
            mid = mul(add(ca, cb), 0.5)
            for k in range(RING_SIDES):
                n = (k + 1) % RING_SIDES
                self.tri(ring_a[k], ring_b[k], ring_b[n], colour, (wa, wb, wb), mid)
                self.tri(ring_a[k], ring_b[n], ring_a[n], colour, (wa, wb, wa), mid)
        for (ring, weight, centre), other, wanted in ((loops[0], loops[1][2], cap_start),
                                                       (loops[-1], loops[-2][2], cap_end)):
            if not wanted:
                continue
            tip = add(centre, mul(sub(centre, other), 0.25))
            inside = add(centre, mul(sub(other, centre), 0.5))
            for k in range(RING_SIDES):
                self.tri(ring[k], ring[(k + 1) % RING_SIDES], tip, colour,
                         (weight, weight, weight), inside)

    def blob(self, centre, radii, colour, weight, rng, rough=0.0, rows=5) -> None:
        """A faceted ellipsoid with per-vertex roughness (heads, crowns, rocks)."""
        rings, rows = [], rows * RING_SIDES // 8
        for r in range(1, rows):
            lat = math.pi * r / rows - math.pi / 2
            rings.append([(math.cos(lat) * math.cos(2 * math.pi * k / RING_SIDES),
                           math.sin(lat),
                           math.cos(lat) * math.sin(2 * math.pi * k / RING_SIDES))
                          for k in range(RING_SIDES)])
        rough_of = {}

        def place(p):
            key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
            if key not in rough_of:
                rough_of[key] = 1.0 + rough * (rng.random() * 2 - 1)
            s = rough_of[key]
            return (centre[0] + p[0] * radii[0] * s, centre[1] + p[1] * radii[1] * s,
                    centre[2] + p[2] * radii[2] * s)
        bottom, top = place((0, -1, 0)), place((0, 1, 0))
        w = (weight, weight, weight)
        for k in range(RING_SIDES):
            n = (k + 1) % RING_SIDES
            self.tri(bottom, place(rings[0][k]), place(rings[0][n]), colour, w, centre)
            self.tri(top, place(rings[-1][n]), place(rings[-1][k]), colour, w, centre)
            for a, b in itertools.pairwise(rings):
                self.tri(place(a[k]), place(b[k]), place(b[n]), colour, w, centre)
                self.tri(place(a[k]), place(b[n]), place(a[n]), colour, w, centre)


def one(joint):
    return ((joint, 1.0), (joint, 0.0))


def pair(row) -> tuple:
    """Two (joint, weight) entries that add up to one, whatever the input holds."""
    merged: dict[int, float] = {}
    for joint, w in row:
        merged[joint] = merged.get(joint, 0.0) + w
    best = sorted(merged.items(), key=lambda kv: -kv[1])[:2]
    total = sum(w for _, w in best) or 1.0
    best = [(j, round(w / total, 4)) for j, w in best]
    return (best[0], best[1]) if len(best) > 1 and best[1][1] > 0.02 else one(best[0][0])


def blend(first, second, t):
    return ((first, 1.0 - t), (second, t))


class Rig:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.parents: list[int] = []
        self.world: list[tuple] = []

    def joint(self, name: str, position, parent: str | None = None) -> int:
        self.names.append(name)
        self.parents.append(self.names.index(parent) if parent else -1)
        self.world.append(position)
        return len(self.names) - 1

    def __getitem__(self, name: str) -> int:
        return self.names.index(name)
