"""The close finish of hair: a picture of strands and the cards that carry it."""

from __future__ import annotations

import numpy as np
from model_close import bend, blur, bright, linear, load, srgb, step
from model_skin import Surface
from PIL import Image


def strands(size: int, seed: int = 7):
    """Four cards of hair side by side: the brightness and the holes between the strands."""
    h, w = size * 4, size * 4
    rng = np.random.default_rng(seed)
    grey, alpha = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    card, y = w // 4, np.arange(h)
    for c in range(4):
        count = (46, 38, 26, 16)[c]
        for _ in range(count):
            u = rng.random()
            root = rng.random() * 0.05 if rng.random() < 0.4 else 0.35 + rng.random() * 0.12
            long = 1 - abs(u * 2 - 1) ** 3 * 0.45 - rng.random() * 0.4
            sway, phase = rng.normal(0, 0.05), rng.random() * 6
            t = y / h
            x = (0.08 + 0.84 * u) + sway * t**2 + 0.012 * np.sin(t * 7 + phase)
            x = (x + (0.5 - x) * t**2 * 0.30) * card
            thick = (1.3 + rng.random() * 1.3) * w / 1024 * np.clip(1.2 - t, 0.35, 1)
            shown = (t >= root) & (t <= long)
            shade = 0.45 + 0.55 * rng.random()
            for dx in range(-3, 4):
                col = np.floor(x).astype(int) + dx
                fill = np.clip(thick - np.abs(col + 0.5 - x) + 0.5, 0, 1) * shown
                ok = (col >= 1) & (col < card - 1) & (fill > 0)
                rows, cols = y[ok], col[ok] + c * card
                f = fill[ok]
                grey[rows, cols] = grey[rows, cols] * (1 - f) + shade * f
                alpha[rows, cols] = np.maximum(alpha[rows, cols], f)
    # the colour runs on under the holes, or the edges of the strands turn black at a distance
    soft_a, soft_g = blur(alpha, 3), blur(grey * alpha, 3)
    full = np.where(alpha > 0.5, grey, soft_g / np.maximum(soft_a, 0.02))
    return np.clip(full, 0.2, 1), alpha


def hair_picture(path, size: int, colour):
    """A photograph of hair (left three quarters) and the strand cards (right), in one colour."""
    wide, side = size * 3 // 4, size // 4
    photo = load(path, (wide, size), alpha=True)
    rgb, alpha = linear(photo[..., :3]), photo[..., 3]
    lum = bright(rgb)
    shown = alpha > 0.5
    lum = lum / max(1e-3, float(np.median(lum[shown]))) if shown.any() else lum
    grey, holes = strands(side)
    grey = np.asarray(Image.fromarray(grey).resize((side, size), Image.Resampling.LANCZOS))
    holes = np.asarray(Image.fromarray(holes).resize((side, size), Image.Resampling.LANCZOS))
    if colour is None:
        tint = np.median(rgb[shown], 0) if shown.any() else np.array([0.1, 0.07, 0.05])
    else:
        tint = np.asarray(colour, np.float32)
    tint = np.maximum(tint, 0.011)  # real black hair still gives back about one hundredth
    # pale hair shows its shadows less: the light goes through the strands
    depth = 0.85 - 0.6 * float(np.clip(bright(tint) * 2.5, 0, 1))
    value = np.concatenate([np.clip(lum, 0.12, 3) ** depth, 0.45 + 1.1 * grey], 1)
    tone = value[..., None] * tint
    slope = np.clip((np.roll(value, -1, 1) - np.roll(value, 1, 1)), -0.8, 0.8)
    rise = np.clip((np.roll(value, -1, 0) - np.roll(value, 1, 0)), -0.4, 0.4)
    dry = np.clip(0.62 - 0.14 * (value - 1), 0.36, 0.8)
    return {
        "base": srgb(np.clip(tone, 0, 1)),
        "alpha": np.concatenate([alpha, holes], 1),
        "normal": bend(slope, rise * 0.5),
        "orm": np.dstack([np.clip(value, 0.4, 1), dry, np.zeros_like(dry)]),
    }


def uv_of(surface: Surface):
    uvs = np.asarray(surface.uvs, np.float32)
    return uvs[np.array([[t for _, t in tri] for tri in surface.triangles()])]


def scatter(points, tris, count: int, rng, uvs):
    """count random places on a mesh: positions, their triangles and their texture places."""
    a, b, c = (points[tris[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pick = rng.choice(len(tris), count, p=area / area.sum())
    u, v = np.sqrt(rng.random(count)), rng.random(count)
    shares = np.stack([1 - u, u * (1 - v), u * v], 1)
    return (
        (
            shares[:, 0, None] * a[pick]
            + shares[:, 1, None] * b[pick]
            + shares[:, 2, None] * c[pick]
        ),
        pick,
        (shares[..., None] * uvs[pick]).sum(1),
    )


def closest(spots, points):
    out = np.empty(len(spots), int)
    square = (points**2).sum(1)
    for i in range(0, len(spots), 256):
        out[i : i + 256] = (square - 2 * spots[i : i + 256] @ points.T).argmin(1)
    return out


def hair_cards(hair: Surface, skin: Surface, person, look: dict, alpha) -> Surface:
    """Strips of strands over a hair model: they break its outline and hide its hard edge."""
    rng = np.random.default_rng(11)
    size = person.height / 1.75
    base = np.asarray(hair.points, np.float32)
    normal = np.asarray(hair.normals(), np.float32)
    head = np.asarray(person.rig.world[person.rig["head"]], np.float32)
    crown = np.array([0, base[:, 1].max(), head[2] - 0.01 * size], np.float32)
    middle = crown - np.array([0, 0.085 * size, -0.005 * size], np.float32)
    flip = ((base - middle) * normal).sum(1) < 0
    flip &= base[:, 1] > head[1]
    normal[flip] *= -1
    tris = np.array([[p for p, _ in t] for t in hair.triangles()])
    outside = ((base[tris].mean(1) - middle) * normal[tris].mean(1)).sum(1) > 0
    tris = tris[outside] if outside.sum() > 50 else tris
    long = base[:, 1].min() < person.rig.world[person.rig["neck"]][1] + 0.02 * size
    count = int(look.get("count", 1100 if long else 1700))
    length = float(look.get("length", 0.20 if long else 0.034)) * size
    parts_n = 6 if long else 3
    if long:  # the outer side is the one away from the neck, whatever way the strip was drawn
        flat = base - (0, 0, head[2] - 0.01 * size)
        out_ = (flat[:, 0] * normal[:, 0] + flat[:, 2] * normal[:, 2]) < 0
        normal[out_ & (base[:, 1] < crown[1] - 0.05 * size)] *= -1
    root, pick, uv = scatter(
        base,
        tris,
        count * 3,
        rng,
        uv_of(hair)[outside] if len(tris) == outside.sum() else uv_of(hair),
    )
    h, w = alpha.shape  # no strand grows where the photograph of the hair is empty
    grown = (
        alpha[
            np.clip((uv[:, 1] * h).astype(int), 0, h - 1),
            np.clip((uv[:, 0] * w).astype(int), 0, w - 1),
        ]
        > 0.8
    )
    root, pick = root[grown][:count], pick[grown][:count]
    count = len(root)
    n = normal[tris[pick]].mean(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    veil = float(look.get("veil", 0))
    if veil:  # strands that start along the hairline and fall over the face
        extra = int(170 * veil)
        # wet locks: strands gather in a few places and leave one eye and the mouth free
        locks = np.array([-0.060, -0.049, -0.032, 0.047, 0.061])
        x = (
            rng.choice(locks, extra, p=[0.24, 0.2, 0.22, 0.14, 0.2]) + rng.normal(0, 0.0035, extra)
        ) * size
        front = base[base[:, 1] > head[1]]
        spots = np.stack(
            [x, np.full(extra, crown[1] - 0.030 * size), np.full(extra, front[:, 2].max())], 1
        )
        spots[:, 1] -= rng.random(extra) * 0.02 * size
        body = np.asarray(skin.points, np.float32)
        at = closest(spots, body)
        root = np.concatenate([root, body[at] + (0, 0.004, 0.006)])
        n = np.concatenate([n, np.asarray(skin.normals(), np.float32)[at]])
        count += extra
    # what the strands may not enter: the head, neck and shoulders, and the hair below them
    body = np.asarray(skin.points, np.float32)
    keep = body[:, 1] > head[1] - 0.32 * size
    solid = np.concatenate([body[keep], base])
    solid_n = np.concatenate([np.asarray(skin.normals(), np.float32)[keep], normal])
    way = root - crown
    way[:, 1] *= 0.35
    way += (
        np.stack(
            [
                rng.normal(0, 0.016, count),
                np.full(count, -0.028 if not long else -0.16),
                np.full(count, 0.012 if not long else 0.0),
            ],
            1,
        )
        * size
    )
    way += rng.normal(0, 0.012, (count, 3)) * size
    reach = length * rng.uniform(0.65, 1.25, count)
    if not long:  # short along the hairline, where the skin shows between the strands
        rim = base[sorted({i for e in hair.border() for i in e})]
        if len(rim):
            gap = np.linalg.norm(root - rim[closest(root, rim)], axis=1)
            reach = reach * (0.45 + 0.55 * step(0.0, 0.03 * size, gap))
    if veil:
        reach[-extra:] = rng.uniform(0.17, 0.30, extra) * size
        way[-extra:] = np.stack(
            [rng.normal(0, 0.05, extra), np.full(extra, -1.0), np.zeros(extra)], 1
        )
    lift = float(look.get("lift", 0.0035 if long else 0.006)) * size
    path, bends = [root - n * 0.002 * size], [n]
    spot, facing = root.copy(), n
    for k in range(1, parts_n + 1):
        t = k / parts_n
        way = way - (way * facing).sum(1, keepdims=True) * facing
        way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
        spot = spot + way * (reach / parts_n)[:, None]
        at = closest(spot, solid)
        facing = solid_n[at]
        deep = ((spot - solid[at]) * facing).sum(1)
        gap = lift * (0.4 + (1.1 if long else 1.6) * t * rng.uniform(0.3, 1.2, count))
        far = np.linalg.norm(spot - solid[at], axis=1) > 0.035 * size
        spot = spot + facing * np.where(far & ~(deep < 0), 0, gap - deep)[:, None]
        if veil:  # hanging free in front of the face: straight down, never into it
            near = (
                np.abs(body[None, keep][0][:, None, :2] - spot[None, -extra:, :2]).max(-1)
                < 0.014 * size
            )
            wall = np.where(near, body[keep][:, None, 2], -9).max(0) + 0.007 * size
            spot[-extra:, 2] = np.maximum(wall, path[-1][-extra:, 2] - 0.004 * size)
            spot[-extra:, 0] = path[-1][-extra:, 0] + rng.normal(0, 0.0015, extra) * size
            spot[-extra:, 1] = path[-1][-extra:, 1] - reach[-extra:] / parts_n
            facing[-extra:] = (0, 0.1, 1)
        path.append(spot.copy())
        bends.append(facing)
        way = way + np.array([0, -0.9 if long else -0.16, 0])
    width = (0.026 if long else 0.017) * size * rng.uniform(0.7, 1.3, count)
    if veil:
        width[-extra:] = rng.uniform(0.007, 0.018, extra) * size
    kind = rng.integers(0, 4, count)
    out = Surface([], [], [], [], [], [])
    owner = [person.body.weights, hair.weights]
    anchor = closest(root, base)
    head_joint = person.rig["head"]
    whole = np.stack(path, 1)
    off = np.stack(
        [
            np.linalg.norm(whole[:, k] - base[closest(whole[:, k], base)], axis=1)
            for k in range(parts_n + 1)
        ],
        1,
    ).max(1)
    rising = (np.diff(whole[..., 1], axis=1) > 0.012 * size).any(1)
    stray = (off > (0.035 if long else 0.03) * size) | (long & rising)
    if veil:
        stray[-extra:] = False
    chosen = np.flatnonzero(~stray)
    for i in chosen:
        first = len(out.points)
        over_face = veil and i >= count - extra
        row = {head_joint: 1.0} if over_face or not long else owner[1][anchor[i]]
        turn = rng.uniform(-0.25, 0.25)
        for k in range(parts_n + 1):
            ahead = path[min(k + 1, parts_n)][i] - path[max(k - 1, 0)][i]
            side = np.cross(bends[k][i], ahead)
            side /= np.linalg.norm(side) + 1e-9
            side = side + bends[k][i] * turn
            t = k / parts_n
            half = side * width[i] * 0.5 * (1 - 0.35 * t)
            for s in (-1, 1):
                out.points.append(tuple(float(c) for c in path[k][i] + half * s))
                out.weights.append(
                    row
                    if k < 2 or not long or over_face
                    else owner[1][closest(path[k][i][None], base)[0]]
                )
                column = (kind[i] + (0.02 if s < 0 else 0.98)) / 4
                row_v = t if long else 0.35 + 0.65 * t  # short cards show the ends of the strands
                out.uvs.append((0.75 + 0.25 * column, row_v * 0.985 + 0.008))
                shade = 0.62 + 0.38 * t
                out.colours.append((shade, shade, shade))
            if k:
                a = first + 2 * k
                out.faces.append((a, a + 1, a - 1, a - 2))
                out.corners.append(out.faces[-1])
    out.bends = [
        tuple(float(c) for c in bends[k][i])
        for i in chosen
        for k in range(parts_n + 1)
        for _ in (0, 1)
    ]
    return out
