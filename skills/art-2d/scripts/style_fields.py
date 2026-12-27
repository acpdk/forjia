"""Smooth shapes, noise and colour mixes for the drawing styles. Not a command."""

from __future__ import annotations

import itertools
import math
import random

_rng = random.Random(7)
_TABLE = [_rng.random() for _ in range(4096)]


def rgb(value: str) -> tuple[int, int, int]:
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def mix(a, b, t: float) -> tuple:
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def noise(x: float, y: float) -> float:
    """Smooth value noise, 0 to 1, one bump per unit."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = ix * 71 + iy * 1531, ix * 71 + iy * 1531 + 1531
    top = _TABLE[a & 4095] * (1 - fx) + _TABLE[(a + 71) & 4095] * fx
    low = _TABLE[b & 4095] * (1 - fx) + _TABLE[(b + 71) & 4095] * fx
    return top * (1 - fy) + low * fy


def curved(points: list, corner: float = 0.45) -> list:
    """An outline whose blunt corners are cut into curves; points and square corners stay."""
    for _ in range(2):
        new = []
        for i, p in enumerate(points):
            a, c = points[i - 1], points[(i + 1) % len(points)]
            u, v = (p[0] - a[0], p[1] - a[1]), (c[0] - p[0], c[1] - p[1])
            size = math.hypot(*u) * math.hypot(*v) or 1.0
            if (u[0] * v[0] + u[1] * v[1]) / size < corner:
                new.append(p)
            else:
                new += [(p[0] - u[0] / 4, p[1] - u[1] / 4), (p[0] + v[0] / 4, p[1] + v[1] / 4)]
        points = new
    return points


def limb_field(points):
    """points: (x, y, radius) in the frame; gives (distance, normal x, normal y)."""
    pairs = list(itertools.pairwise(points)) if len(points) > 1 else [(points[0], points[0])]

    def field(x, y):
        best = (1e9, 0.0, 0.0)
        for (ax, ay, ar), (bx, by, br) in pairs:
            dx, dy = bx - ax, by - ay
            t = ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0)
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            r = ar + (br - ar) * t
            u, v = x - ax - dx * t, y - ay - dy * t
            d = math.hypot(u, v) - r
            if d < best[0]:
                best = (d, u / (r or 1), v / (r or 1))
        return best
    most = max(p[2] for p in points)
    return (min(p[0] for p in points) - most, min(p[1] for p in points) - most,
            max(p[0] for p in points) + most, max(p[1] for p in points) + most), field


def part_field(part: dict, pose):
    """(bounds, field) of a posed ellipse, limb or poly."""
    bone, kind = part.get("bone"), part["shape"]
    if kind == "ellipse":
        cx, cy = pose.world(bone, part["at"])
        sx, sy = pose.scale(bone)
        rx, ry = max(0.05, part["r"][0] * sx), max(0.05, part["r"][1] * sy)
        angle = math.radians(pose.turn(bone) + part.get("rot", 0))
        c, s, reach = math.cos(angle), math.sin(angle), max(rx, ry)

        def ellipse(x, y):
            dx, dy = x - cx, y - cy
            u, v = (dx * c + dy * s) / rx, (dy * c - dx * s) / ry
            k0 = math.hypot(u, v)
            k1 = math.hypot(u / rx, v / ry)
            d = k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(rx, ry)
            return d, u * c - v * s, u * s + v * c
        return (cx - reach, cy - reach, cx + reach, cy + reach), ellipse
    if kind == "limb":
        size = sum(pose.scale(bone)) / 2
        return limb_field([(*pose.world(bone, p[:2]), p[2] * size) for p in part["path"]])
    points = [pose.world(bone, p) for p in curved([tuple(p) for p in part["points"]])]
    bevel = max(0.3, float(part.get("bevel", 2)) * 1.3)
    sides = [(ax, ay, bx - ax, by - ay) for (ax, ay), (bx, by) in
             zip(points, points[1:] + points[:1])]

    def poly(x, y):
        inside, near, ex, ey = False, 1e18, 0.0, 0.0
        for ax, ay, dx, dy in sides:
            px, py = x - ax, y - ay
            if (py < 0) != (py - dy < 0) and px < dx * py / dy:
                inside = not inside
            t = (px * dx + py * dy) / ((dx * dx + dy * dy) or 1.0)
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            u, v = dx * t - px, dy * t - py
            d = u * u + v * v
            if d < near:
                near, ex, ey = d, u, v
        size = math.sqrt(near)
        if not inside:
            return size, 0.0, 0.0
        lean = max(0.0, 1 - size / bevel) * 0.85 / (size or 1.0)
        return -size, ex * lean, ey * lean
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)), poly


def dots(part: dict, pose) -> list[tuple]:
    """A pixels part as smooth marks: neighbours of one colour join. (bounds, field, cell)"""
    x0, y0 = pose.world(part.get("bone"), part["at"])
    cells = {(x, y): c for y, row in enumerate(part["rows"]) for x, c in enumerate(row) if c}
    marks: dict[str, list] = {}
    for (x, y), cell in cells.items():
        joined = False
        for dx, dy in ((1, 0), (0, 1), (1, 1), (-1, 1)):
            if cells.get((x + dx, y + dy)) == cell:
                marks.setdefault(cell, []).append(((x, y), (x + dx, y + dy)))
                joined = True
        if not joined and not any(cells.get((x - dx, y - dy)) == cell for dx, dy in (
                (1, 0), (0, 1), (1, 1), (-1, 1))):
            marks.setdefault(cell, []).append(((x, y), (x, y)))
    out = []
    for cell, lines in marks.items():
        fields = [limb_field([(x0 + x + 0.5, y0 - y - 0.5, 0.56) for x, y in line])
                  for line in lines]

        def field(x, y, fields=fields):
            return min(f(x, y) for _, f in fields)
        boxes = [b for b, _ in fields]
        out.append(((min(b[0] for b in boxes), min(b[1] for b in boxes),
                     max(b[2] for b in boxes), max(b[3] for b in boxes)), field, cell))
    return out
