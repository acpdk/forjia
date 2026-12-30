"""The leaves of a grown tree, one card each. Imported by grow_tree.py, never run."""

from __future__ import annotations

import math
import random

from tree_glb import Part
from tree_growth import GOLDEN, side_of, turned, unit

DEFAULTS = {
    "size": 0.13,        # m, length of a leaf or of a sprig of needles
    "per_node": 3.0,     # how many on each node of a twig; under 1, only on some
    "years": 2,          # how old the twigs that still have leaves are
    "angle": 60.0,       # degrees between a leaf and its twig
    "crossed": False,    # two cards crossed for each: sprigs of needles
    "droop": 0.3,        # how much leaves hang
    "curl": 0.12,        # how far a leaf is from flat
    "messy": 0.6,        # how differently they face
    "soft": 0.7,         # how much the crown is lit as one round shape
    "light_height": 0.5,  # height in the crown that leaves face away from, 0 the foot, 1 the top
    "dark": 0.55,        # how dark the inside of the crown is
    "vary": 0.12,        # how much the colour changes from leaf to leaf
}
CARD = ((-1.0, 0.0), (1.0, 0.0), (1.0, 1.0), (-1.0, 1.0))
KITE = ((0.0, 0.0), (1.0, 0.45), (0.0, 1.0), (-1.0, 0.45))   # a leaf without a picture


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def make(tree, which, rules, sheet, about) -> Part:
    """The leaves of the tree `which` of a stand. `sheet`: cells, grid and widths, or None.
    `about`: origin, years grown, twig radius, how level branches are, detail, seed."""
    part = Part()
    nodes = [i for i, root in enumerate(tree.root) if root == which and not tree.dead[i]]
    if rules["per_node"] <= 0:
        return part
    low = [min(tree.point[i][k] for i in nodes) for k in range(3)]
    high = [max(tree.point[i][k] for i in nodes) for k in range(3)]
    heart = [(a + b) / 2 for a, b in zip(low, high, strict=True)]
    heart[1] = low[1] + (high[1] - low[1]) * rules["light_height"]
    for i in nodes:
        is_young = about["years"] - tree.year[i] <= rules["years"]
        if tree.parent[i] >= 0 and is_young and tree.radius[i] <= about["twig"] * 5:
            # Each node has its own luck, so a lower detail keeps the places of the leaves.
            leaves_of(part, tree, i, (rules, sheet, about, heart),
                      random.Random(about["seed"] * 1_000_003 + i))
    return part


def leaves_of(part, tree, i, what, rng):
    rules, sheet, about, heart = what
    start, end, way = tree.point[tree.parent[i]], tree.point[i], tree.way[i]
    is_end = tree.main[i] < 0
    count = math.floor(rules["per_node"] * (1.6 if is_end else 1.0) + rng.random())
    light = 0.42 + 0.58 * math.exp(-tree.shade[i] * rules["dark"])
    out = unit(*(a - b for a, b in zip(end, heart, strict=True)))
    side = side_of(way)
    up = turned(side, way, math.pi / 2)
    bigger = about["detail"] ** -0.5
    for k in range(count):
        is_last = is_end and k == 0
        along = 1.0 if is_last else (k + rng.random()) / count
        base = tuple(a + (b - a) * along for a, b in zip(start, end, strict=True))
        opened = 0.15 if is_last else math.radians(rules["angle"]) * rng.uniform(0.75, 1.25)
        around = (i + k) * GOLDEN + rng.uniform(-0.5, 0.5)
        x, y, z = turned(turned(way, up, opened), way, around)
        way_of = unit(x, y * (1 - about["flat"] * 0.6) - rules["droop"] * rng.uniform(0.5, 1.5), z)
        messy = rules["messy"]
        facing = unit(out[0] * 0.45 + rng.uniform(-messy, messy),
                      1 + out[1] * 0.45 + rng.uniform(-messy, messy),
                      out[2] * 0.45 + rng.uniform(-messy, messy))
        length = rules["size"] * rng.uniform(0.65, 1.2) * bigger
        cell = rng.randrange(sheet["cells"]) if sheet else 0
        vary, dim = rules["vary"], light * rng.uniform(0.88, 1.12)
        colour = [(1 + rng.uniform(-vary, vary)) * dim for _ in range(3)]
        curl = length * rules["curl"] * rng.uniform(0.4, 1.4)
        is_kept = rng.random() < about["detail"]
        across = unit(*cross(way_of, facing))
        for _ in range((2 if rules["crossed"] else 1) if is_kept else 0):
            card(part, (base, way_of, across, out), (length, curl, colour, cell),
                 (rules["soft"], sheet, about["origin"]))
            across = unit(*cross(way_of, across))


def card(part, place, leaf, how):
    (base, way, across, out), (length, curl, colour, cell) = place, leaf
    soft, sheet, origin = how
    up = unit(*cross(across, way))
    over = up if up[1] >= 0 else tuple(-c for c in up)
    wide = sheet["widths"][cell] if sheet else 0.5
    ids = []
    for n, (x, y) in enumerate(CARD if sheet else KITE):
        bend = curl if n % 2 == 0 else -curl
        half = x * length * wide * 0.5
        point = [base[k] + way[k] * length * y + across[k] * half + up[k] * bend - origin[k]
                 for k in range(3)]
        normal = unit(*(over[k] + out[k] * soft + across[k] * x * 0.25 for k in range(3)))
        uv = (0.5, 0.5)
        if sheet:
            row, column = divmod(cell, sheet["grid"])
            uv = ((column + 0.5 + x * wide * 0.49) / sheet["grid"],
                  (row + 0.99 - y * 0.98) / sheet["grid"])
        ids.append(part.add(point, normal, uv, colour))
    a, b, c, d = ids
    part.faces.extend((a, b, c, a, c, d))
