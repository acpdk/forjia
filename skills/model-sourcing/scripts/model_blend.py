"""Smooth blended bodies for model_kit.py: rounded bones that melt into one closed surface."""

from __future__ import annotations

import itertools
import math

from model_math import add, dot, lerp, mul, norm, sub
from model_shapes import Shape, ShapeError, clean

MAX_CELLS = 96        # cells along the longest side of a blended body


def _field(item):
    """(distance function, low corner, high corner) of one ball, limb or block."""
    kind = item["kind"]
    if kind == "ball":
        centre, radii = item["at"], item["radii"]
        small = min(radii)

        def ball(p):
            q = [(a - c) / r for a, c, r in zip(p, centre, radii)]
            k0 = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
            k1 = math.sqrt(sum((v / r) ** 2 for v, r in zip(q, radii)))
            return k0 * (k0 - 1) / k1 if k1 > 1e-9 else -small
        return ball, [c - r for c, r in zip(centre, radii)], [c + r for c, r in zip(centre, radii)]
    if kind == "limb":
        points = item["path"]

        def limb(p):
            best = 1e9
            for (a, ra), (b, rb) in itertools.pairwise(points):
                ab, ap = sub(b, a), sub(p, a)
                t = min(1.0, max(0.0, dot(ap, ab) / (dot(ab, ab) or 1.0)))
                best = min(best, math.dist(ap, mul(ab, t)) - (ra + (rb - ra) * t))
            return best
        return limb, [min(a[i] - r for a, r in points) for i in range(3)], \
            [max(a[i] + r for a, r in points) for i in range(3)]
    centre, half, soft = item["at"], [s / 2 for s in item["size"]], item["round"]

    def block(p):
        q = [abs(a - c) - h + soft for a, c, h in zip(p, centre, half)]
        out = math.sqrt(sum(max(v, 0.0) ** 2 for v in q))
        return out + min(max(q), 0.0) - soft
    return block, [c - h for c, h in zip(centre, half)], [c + h for c, h in zip(centre, half)]


def blend(items, smooth, detail=26) -> tuple[Shape, list[int]]:
    """One skin over many balls, limbs and blocks (smooth union, then naive surface nets).

    Returns the shape and, per triangle, the index of the item it belongs to (for colours).
    Items with "cut" are carved out. Weights follow the items' joints near each vertex.
    """
    solid = [i for i, item in enumerate(items) if not item.get("cut")]
    if not solid:
        raise ShapeError("a blend needs at least one item that is not a cut")
    fields = [_field(item) for item in items]
    low = [min(fields[i][1][a] for i in solid) for a in range(3)]
    high = [max(fields[i][2][a] for i in solid) for a in range(3)]
    detail = max(6, min(int(detail), MAX_CELLS))
    cell = max(h - lo for lo, h in zip(low, high)) / detail
    if cell <= 0:
        raise ShapeError("a blend is empty: check its sizes")
    pad = smooth * 0.25 + cell * 1.5
    low = [v - pad for v in low]
    dims = [math.ceil((h + pad - lo) / cell) + 2 for lo, h in zip(low, high)]

    def value(p):
        # polynomial smooth minimum (Quilez): only the items close to the surface mix
        total = 1e9
        for i in solid:
            d = fields[i][0](p)
            h = max(smooth - abs(total - d), 0.0) / smooth if smooth > 0 else 0.0
            total = min(total, d) - h * h * smooth * 0.25
        for i, item in enumerate(items):
            if item.get("cut"):
                total = max(total, -fields[i][0](p))
        return total
    nx, ny, nz = dims
    grid = [value((low[0] + x * cell, low[1] + y * cell, low[2] + z * cell))
            for x in range(nx) for y in range(ny) for z in range(nz)]

    def at(x, y, z):
        return grid[(x * ny + y) * nz + z]
    corners = list(itertools.product((0, 1), repeat=3))
    edges = [(a, b) for a, b in itertools.combinations(corners, 2)
             if sum(abs(i - j) for i, j in zip(a, b)) == 1]
    verts, where = [], {}
    for x, y, z in itertools.product(range(nx - 1), range(ny - 1), range(nz - 1)):
        values = {c: at(x + c[0], y + c[1], z + c[2]) for c in corners}
        inside = sum(v < 0 for v in values.values())
        if inside in (0, 8):
            continue
        hits = []
        for a, b in edges:
            va, vb = values[a], values[b]
            if (va < 0) != (vb < 0):
                hits.append(lerp(a, b, va / (va - vb)))
        mean = [sum(h[i] for h in hits) / len(hits) for i in range(3)]
        where[x, y, z] = len(verts)
        verts.append(tuple(low[i] + ((x, y, z)[i] + mean[i]) * cell for i in range(3)))
    faces = []
    for x, y, z in itertools.product(range(1, nx - 1), range(1, ny - 1), range(1, nz - 1)):
        here = at(x, y, z) < 0
        for axis, (dx, dy, dz) in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            if here == (at(x + dx, y + dy, z + dz) < 0):
                continue
            u, v = [(0, 1, 0), (1, 0, 0), (1, 0, 0)][axis], [(0, 0, 1), (0, 0, 1), (0, 1, 0)][axis]
            ring = [where[x - a * u[0] - b * v[0], y - a * u[1] - b * v[1],
                          z - a * u[2] - b * v[2]] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if here == (axis == 1):  # the Y axis has the other handedness
                ring.reverse()
            faces += [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
    shape = clean(verts, faces)
    step = cell * 0.5
    shape.normals = [norm(tuple(
        value(add(p, tuple(step * (a == i) for i in range(3))))
        - value(sub(p, tuple(step * (a == i) for i in range(3)))) for a in range(3)))
        for p in shape.verts]
    reach = max(smooth, cell)
    owners = []
    shape.weights = []
    for p in shape.verts:
        near = sorted((fields[i][0](p), i) for i in solid)
        owners.append(near[0][1])
        shares: dict = {}
        for d, i in near:
            joint = items[i].get("joint")
            shares[joint] = max(shares.get(joint, 0.0), math.exp(-(d - near[0][0]) / reach * 2.5))
        best = sorted(shares.items(), key=lambda kv: -kv[1])[:2]
        shape.weights.append(best)
    colours = []
    for a, b, c in shape.faces:
        votes = [owners[a], owners[b], owners[c]]
        colours.append(max(votes, key=votes.count))
    return shape, colours
