"""Trunk, branches and roots of a grown tree. Imported by grow_tree.py, never run.

Every branch is a tube along its nodes. The thick ones have the relief of the bark, the scars of
the branches that died and a foot that opens into roots.
"""

from __future__ import annotations

import math
import random
from itertools import pairwise

from tree_glb import Part
from tree_growth import side_of, unit

DEFAULTS = {
    "roots": 6,          # roots that show around the foot
    "flare": 0.6,        # how much the foot opens
    "bump": 0.06,        # how uneven the round of a branch is
    "gnarl": 0.0,        # ridges along the trunk of an old tree
    "scars": 0.25,       # share of the dead branches of the trunk that leave a scar
    "relief_m": 0.02,    # m that the bark comes out, with a picture of heights
    "thick": 0.09,       # m, radius from which a branch shows that relief
    "thinnest": 0.0,     # m, branches that start thinner are not drawn: needles hide them
    "dark": 0.55,        # how dark the wood inside the crown is
}
TAU = math.tau
LEAST_SIDES = 28     # sides of a thick trunk, and the most it gets
MOST_SIDES = 128


def hashed(x, y, z):
    n = (x * 374761393 ^ y * 668265263 ^ z * 1274126177) & 0xFFFFFFFF
    n = ((n ^ n >> 13) * 1103515245) & 0xFFFFFFFF
    return ((n ^ n >> 16) & 0xFFFF) / 65535


def noise(x, y, z):
    """Smooth noise from 0 to 1."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z)
    u, v, w = x - i, y - j, z - k
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    total = 0.0
    for a, p in ((0, 1 - u), (1, u)):
        for b, q in ((0, 1 - v), (1, v)):
            low, high = hashed(i + a, j + b, k), hashed(i + a, j + b, k + 1)
            total += p * q * (low + (high - low) * w)
    return total


def between(a, b, share):
    return tuple(p + (q - p) * share for p, q in zip(a, b, strict=True))


def flat_noise(rng):
    return rng.uniform(-1, 1)


class Wood:
    """`bark`: tile_m, and heights as (size, bytes) or None. `about`: origin, detail, seed."""

    def __init__(self, tree, which, rules, bark, about):
        self.tree, self.which, self.rules, self.bark = tree, which, rules, bark
        self.origin, self.detail = about["origin"], about["detail"]
        self.rng = random.Random(about["seed"] * 7919 + which)
        self.part = Part()
        self.foot = tree.radius[which]
        self.turn = self.rng.uniform(0, 100)
        many = int(rules["roots"])
        self.roots = [((k + flat_noise(self.rng) * 0.32) / many * TAU, self.rng.uniform(0.7, 1.3))
                      for k in range(many)]
        self.scars = self.find_scars()

    def find_scars(self):
        tree, scars = self.tree, []
        for i, parent in enumerate(tree.parent):
            if not tree.dead[i] or tree.order[i] != 1 or tree.root[i] != self.which:
                continue
            radius, at = tree.radius[parent], tree.point[parent]
            if tree.order[parent] or tree.dead[parent] or radius < 0.07:
                continue
            if self.rng.random() < self.rules["scars"] and all(
                    math.dist(at, scar[0]) > radius * 1.3 for scar in scars):
                scars.append((at, tree.way[i], radius * self.rng.uniform(0.3, 0.65)))
        return scars

    def make(self) -> Part:
        tree, thinnest = self.tree, self.rules["thinnest"] + 0.006 * (1 / self.detail - 1)
        heads = [(-1, self.which)]
        while heads:
            start, head = heads.pop()
            chain, i = [], head
            if start >= 0:
                chain.append((tree.point[start], tree.radius[head] * 1.15, self.light(start)))
            while i >= 0:
                heads.extend((i, kid) for kid in tree.kids[i])
                chain.append((tree.point[i], tree.radius[i], self.light(i)))
                last, i = i, tree.main[i]
            is_snapped = tree.cut[last] and tree.radius[head] > 0.004
            if len(chain) > 1 and (tree.radius[head] >= thinnest or start < 0):
                self.branch(chain, start < 0, is_snapped)
        for at, big in self.roots:
            self.root(at, big)
        return self.part

    def light(self, i):
        return math.exp(-self.tree.shade[i] * self.rules["dark"])

    def branch(self, chain, is_trunk, is_snapped):
        thickest = chain[0][1] if is_trunk else chain[1][1]
        if not is_snapped:
            point, radius, light = chain[-1]
            chain[-1] = (point, radius * 0.5, light)
        chain = simpler(chain, 1 / self.detail)
        if thickest > 0.02:
            chain = curved(chain)
        is_thick = thickest > self.rules["thick"]
        if is_thick:
            chain = self.finer(chain, is_trunk)
        radius = chain[1][1]
        if is_thick:
            sides = min(MOST_SIDES, max(LEAST_SIDES, int(radius * 420))) * self.detail
        else:
            sides = min(40, radius * 110) * self.detail
        self.tube(chain, max(3, int(sides)), (is_trunk, is_thick, is_snapped))

    def finer(self, chain, is_trunk):
        """More rings, for the relief to show; fewer where nobody stands close."""
        out = []
        if is_trunk:
            (x, y, z), radius, light = chain[0]
            out.append(((x, y - 0.3, z), radius, light))
        for a, b in pairwise(chain):
            want = (0.03 + max(0.0, a[0][1] - 2.5) * 0.012) / self.detail
            steps = max(1, math.ceil(math.dist(a[0], b[0]) / want)) if a[1] > 0.05 else 1
            for k in range(steps):
                u = k / steps
                out.append((between(a[0], b[0], u), a[1] + (b[1] - a[1]) * u,
                            a[2] + (b[2] - a[2]) * u))
        return [*out, chain[-1]]

    def tube(self, chain, sides, kind):
        is_trunk, is_thick, is_snapped = kind
        around = max(1, round(TAU * chain[1][1] / self.bark["tile_m"]))
        climb = min(around / (TAU * chain[1][1]), 5 / self.bark["tile_m"])
        v, first, last = self.rng.random(), self.part.count, len(chain) - 1
        across = side_of(unit(*sub(chain[1][0], chain[0][0])))
        rings, turns = [], [(math.cos(j / sides * TAU), math.sin(j / sides * TAU))
                            for j in range(sides)]
        for k, (centre, radius, light) in enumerate(chain):
            way = unit(*sub(chain[min(k + 1, last)][0], chain[max(k, 1) - 1][0]))
            lean = sum(a * b for a, b in zip(across, way, strict=True))
            across = unit(*(a - b * lean for a, b in zip(across, way, strict=True)))
            other = cross(way, across)
            v += math.dist(centre, chain[k - 1][0]) * climb if k else 0
            shine = 0.35 + 0.65 * light
            if is_trunk and is_thick:   # the foot is in the shade of the grass
                shine *= 0.72 + 0.28 * max(0.0, min(1.0, centre[1] / 0.35))
            ring = []
            for j, (cos, sin) in enumerate(turns):
                w = tuple(a * cos + b * sin for a, b in zip(across, other, strict=True))
                r = self.uneven(centre, radius, w, (cos, sin)) if sides > 8 else radius
                if is_trunk:
                    r = self.trunk(centre, radius, w, r)
                if is_thick and self.bark["heights"]:
                    fade = max(0.0, min(1.0, (radius - 0.03) / 0.07)) * self.rules["relief_m"]
                    r += fade * (self.height(j / sides * around, v) - 0.6)
                ring.append(([c + a * r for c, a in zip(centre, w, strict=True)], w))
            rings.append((ring, v, shine))
        self.skin(rings, sides, around)
        end, before = chain[-1], chain[-2]
        way = unit(*sub(end[0], before[0]))
        long = end[1] * (2.5 if is_snapped else 2.0)
        tip = [p + a * long - o for p, a, o in zip(end[0], way, self.origin, strict=True)]
        point = self.part.add(tip, way, (0.5, v + 0.05), (0.7, 0.7, 0.7))
        ring = first + last * (sides + 1)
        for j in range(sides):
            self.part.faces.extend((ring + j, ring + j + 1, point))

    def uneven(self, centre, radius, w, turn):
        x, y, z = centre
        bump, gnarl = self.rules["bump"], self.rules["gnarl"]
        r = radius * (1 + bump * 4 * (noise(w[0] * 1.4 + x * 1.3, w[1] * 1.4 + y * 1.3 + 7,
                                            w[2] * 1.4 + z * 1.3) - 0.5)
                      + bump * 1.5 * (noise(w[0] * 4 + x * 1.5, w[1] * 4 + y * 1.5,
                                            w[2] * 4 + z * 1.5) - 0.5))
        if gnarl > 0:
            ridge = 1 - abs(noise(turn[0] * 1.7 + self.turn, y * 0.55 + turn[1] * 0.3,
                                  turn[1] * 1.7) * 2 - 1)
            r *= 1 + gnarl * min(1.0, radius / 0.2) * (ridge * ridge - 0.45)
        return r

    def trunk(self, centre, radius, w, r):
        """Opens the foot towards each root and closes the scars."""
        y = centre[1]
        near = min(1.6, math.exp(-(y + 0.05) / (self.foot * 1.5)))
        high = min(1.0, math.exp(-y / (self.foot * 7)))
        lobes = 0.0
        if high > 0.01:
            here, narrow = math.atan2(w[2], w[0]), 0.62 - 0.22 * min(near, 1.0)
            for at, big in self.roots:
                apart = abs((here - at + math.pi) % TAU - math.pi)
                lobes += big * math.exp(-(apart / narrow) ** 2)
        r *= 1 + self.rules["flare"] * near * (0.18 + 1.05 * lobes) + 0.1 * high * (lobes - 0.5)
        for at, way, big in self.scars:
            if abs(y - at[1]) > big * 2.5 + radius * 3:
                continue
            face = max(0.3, sum(a * b for a, b in zip(way, w, strict=True)))
            far = math.dist([c + a * radius for c, a in zip(centre, w, strict=True)],
                            [c + a * radius / face for c, a in zip(at, way, strict=True)]) / big
            if far < 2.5:
                r += big * 0.35 * (math.exp(-far * far) - 0.75 * math.exp(-(far * 2.6) ** 2))
        return r

    def height(self, u, v):
        size, data = self.bark["heights"]
        x, y = (u % 1) * size, (v % 1) * size
        i, j = int(x) % size, int(y) % size
        a, b = x - int(x), y - int(y)
        right, below = (i + 1) % size, (j + 1) % size * size
        j *= size
        top = data[j + i] * (1 - a) + data[j + right] * a
        low = data[below + i] * (1 - a) + data[below + right] * a
        return (top * (1 - b) + low * b) / 255

    def skin(self, rings, sides, around):
        """Vertices, with normals from the shape itself, and the faces between the rings."""
        part, last, first = self.part, len(rings) - 1, self.part.count
        for k, (ring, v, shine) in enumerate(rings):
            after, before = rings[min(k + 1, last)][0], rings[max(k, 1) - 1][0]
            for j in range(sides + 1):
                point, normal = ring[j % sides]
                if sides > 5:
                    turn = sub(ring[(j + 1) % sides][0], ring[(j - 1) % sides][0])
                    normal_of = unit(*cross(sub(after[j % sides][0], before[j % sides][0]), turn))
                    is_in = sum(a * b for a, b in zip(normal_of, normal, strict=True)) < 0
                    normal = tuple(-a for a in normal_of) if is_in else normal_of
                part.add(sub(point, self.origin), normal, (j / sides * around, v), (shine,) * 3)
        for k in range(last):
            row = first + k * (sides + 1)
            for a in range(row, row + sides):
                b = a + sides + 1
                part.faces.extend((a, a + 1, b, a + 1, b + 1, b))

    def root(self, at, big):
        """A root that comes out at the foot and goes back into the ground."""
        rng, foot = self.rng, self.foot
        long, steps = foot * rng.uniform(3.5, 7.5) * big, max(6, int(26 * self.detail))
        x, _, z = self.tree.point[self.which]
        point = (x + math.cos(at) * foot * 0.75, foot * 0.5 * big, z + math.sin(at) * foot * 0.75)
        path, way, down = [(point, foot * 0.42 * big)], at, 0.3
        for k in range(steps):
            u = (k + 1) / steps
            way += flat_noise(rng) * 0.3 * math.sqrt(26 / steps)
            radius = foot * 0.42 * big * (1 - u * 0.55) * (1 - 0.35 * min(u, 0.15) / 0.15)
            deep = 0.02 + 0.05 * (noise(way, u * 7, at * 9) - 0.3) - u * u * 0.22
            down = down * 0.6 + 0.4
            point = (point[0] + math.cos(way) * long / steps,
                     point[1] + (deep + radius * 0.2 - point[1]) * 0.35 * down * 26 / steps,
                     point[2] + math.sin(way) * long / steps)
            path.append((point, radius))
        sides, wide = max(6, int(14 * self.detail)), TAU * foot * 0.3
        around, v = max(1, round(wide / self.bark["tile_m"])), rng.random()
        rings, last = [], len(path) - 1
        for k, (centre, radius) in enumerate(path):
            way_of = unit(*sub(path[min(k + 1, last)][0], path[max(k, 1) - 1][0]))
            across = side_of(way_of)
            other = cross(way_of, across)
            v += math.dist(centre, path[k - 1][0]) * around / wide if k else 0
            ring = []
            for j in range(sides):
                cos, sin = math.cos(j / sides * TAU), math.sin(j / sides * TAU)
                w = tuple(a * cos + b * sin for a, b in zip(across, other, strict=True))
                r = radius * (0.85 + 0.35 * noise(*(a * 1.5 + c * 5 for a, c in
                                                    zip(w, centre, strict=True))))
                if self.bark["heights"]:
                    relief = self.height(j / sides * around, v) - 0.6
                    r += self.rules["relief_m"] * 0.7 * relief
                ring.append(([c + a * r for c, a in zip(centre, w, strict=True)], w))
            rings.append((ring, v, 0.75))
        self.skin(rings, sides, around)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def simpler(chain, coarse):
    """Without the points that a straight branch does not need."""
    out = [chain[0]]
    for k, (point, radius, light) in enumerate(chain[1:], 1):
        if 1 < k < len(chain) - 1:
            start = out[-1][0]
            way, there = unit(*sub(chain[k + 1][0], start)), sub(point, start)
            along = sum(a * b for a, b in zip(way, there, strict=True))
            off = math.dist(there, [a * along for a in way])
            is_near = math.dist(point, start) < (0.12 + radius * 3) * coarse
            if off < (0.004 + radius * 0.25) * coarse and is_near:
                continue
        out.append((point, radius, light))
    return out


def curved(chain):
    """A Catmull-Rom curve through the points."""
    out, last = [], len(chain) - 1
    for k in range(last):
        a, b, c, d = (chain[max(0, min(last, k + n))] for n in (-1, 0, 1, 2))
        steps = 3 if b[1] > 0.05 else 2
        for s in range(steps):
            u = s / steps
            point = tuple(0.5 * (2 * q + (r - p) * u + (2 * p - 5 * q + 4 * r - t) * u * u
                                 + (3 * q - p - 3 * r + t) * u ** 3)
                          for p, q, r, t in zip(a[0], b[0], c[0], d[0], strict=True))
            out.append((point, b[1] + (c[1] - b[1]) * u, b[2] + (c[2] - b[2]) * u))
    return [*out, chain[-1]]
