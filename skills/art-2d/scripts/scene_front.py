"""Play-layer kinds of pixel_scene.py: ground, grass, walls, props, light, leaves and sprites.

Not a command. The play layer has the ink outline and the full contrast; walls behind it take a
ramp of their own with close shades, so the eye goes to what can be touched.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import sprite_kit
from pixel_canvas import Canvas, dither, shade_of
from sprite_draw import draw
from sprite_poses import poses_of
from sprite_sheet import InputError
from sprite_spec import read_spec

# ---------------------------------------------------------------- ground

def bricks(c: Canvas, box, rng, ramp, base, dark) -> None:
    x0, y0, x1, y1 = box
    y, row = y0, 0
    while y < y1:
        tall, x = 8 if row else 10, x0 - rng.randint(0, 8)
        while x < x1:
            wide = rng.choice((10, 14, 14, 18, 22))
            body = max(0, base - int((y - y0) / dark)) + (rng.random() < 0.12)
            for j in range(y, min(y + tall, y1)):
                for i in range(max(x, x0), min(x + wide, x1)):
                    if j == y + tall - 1 or i == x + wide - 1:
                        c.set(i, j, "ink", 0)
                    else:
                        edge = (j == y or i == x) - (j == y + tall - 2 or i == x + wide - 2)
                        c.set(i, j, ramp, body + edge)
            if wide > 12 and body and rng.random() < 0.25:
                a = x + rng.randint(3, wide - 4)
                for j in range(y + 1, min(y + tall - 2, y1)):
                    if x0 < a < x1:
                        c.set(a, j, ramp, body - 1)
                    a += rng.choice((-1, 0, 1))
            x += wide
        y, row = y + tall, row + 1


def packed(box, rng) -> list[tuple]:
    """Stones of four sizes, big ones first: (x, y, radius, cos, sin, squash, tone, cracked)."""
    x0, y0, x1, y1 = box
    area, stones = (x1 - x0 + 16) * (y1 - y0 + 16), []
    for radius, share in ((13, 0.26), (9, 0.3), (6, 0.5), (3.5, 0.6)):
        for _ in range(int(area * share / radius ** 2 * 3)):
            x, y = rng.uniform(x0 - 8, x1 + 8), rng.uniform(y0 - 8, y1 + 8)
            r = radius * rng.uniform(0.85, 1.15)
            if all(math.hypot(x - s[0], y - s[1]) > (r + s[2]) * 0.86 for s in stones):
                lean = rng.uniform(-0.5, 0.5)
                stones.append((x, y, r, math.cos(lean), math.sin(lean), rng.uniform(1.1, 1.5),
                               rng.choice((-1, 0, 0, 0, 0, 1)), r > 8 and rng.random() < 0.4))
    return stones


def rocks(c: Canvas, box, rng, ramp, base, dark) -> None:
    """Boulders among small stones and pockets of soil: no two alike, so a long wall never tiles."""
    x0, y0, x1, y1 = box
    stones = packed(box, rng)
    for y in range(y0, y1):
        row = [s for s in stones if abs(y - s[1]) < s[2] + 9]
        for x in range(x0, x1):
            near = []
            for k, (a, b, r, cos, sin, flat, *_) in enumerate(row):
                u, v = x - a, y - b
                if abs(u) < r + 9:
                    near.append((math.hypot(u * cos + v * sin, (v * cos - u * sin) * flat) - r, k))
            near.sort()
            gap, k = near[0] if near else (9, 0)
            other = near[1][0] if len(near) > 1 else 9
            if gap > 2.5:  # soil between the stones
                c.set(x, y, ramp, 1 if (x * 7 + y * 13) % 11 == 0 and y - y0 < dark * 2 else 0)
            elif gap > 1.4 or other - gap < 1.5:
                c.set(x, y, "ink", 0)
            else:
                a, b, r, _, _, _, tone, cracked = row[k]
                deep = max(0, base - int(max(0, b - y0) / dark))
                lean = ((a - x) * 0.5 + (b - y) * 1.1) / r
                crack = cracked and abs(x - a - 2 * math.sin(y * 0.9)) < 0.6 and y > b - r * 0.3
                c.set(x, y, ramp, max(0, deep + (tone if deep else max(0, tone))
                                      + (lean > 0.42) - (lean < -0.42 or crack)))


def earth(c: Canvas, box, rng, ramp, base, dark) -> None:
    """Soil in wavy strata with set-in stones."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            wave = 2.5 * math.sin(x * 0.11 + y0) + 1.5 * math.sin(x * 0.29)
            c.set(x, y, ramp, max(0, base - int((y - y0 + wave) / dark)))
    for _ in range((x1 - x0) * (y1 - y0) // 170):
        x, y, r = rng.randint(x0 + 4, x1 - 5), rng.randint(y0 + 12, max(y0 + 12, y1 - 4)), \
            rng.uniform(1.6, 3.6)
        body = max(0, base - int((y - y0) / dark))
        c.ball(x, y, r * 1.4, r, ramp, [body - 1 if body else 1, body + 1, body + 2])


GROUNDS = {"bricks": bricks, "rocks": rocks, "earth": earth}


def ground(c: Canvas, scene, *, box, of="bricks", ramp="stone", shade=2, dark=26, seed=0) -> None:
    """A solid mass in box [left, top, right, bottom]; a shade darker every `dark` rows."""
    if of not in GROUNDS:
        raise InputError(f"ground of must be one of {', '.join(GROUNDS)}")
    x0, y0, x1, y1 = box
    GROUNDS[of](c, box, random.Random(f"{scene.seed}-{seed}"), ramp, shade, dark)
    side = x1 - 2 if scene.sun[0] > (x0 + x1) / 2 else x0 + 1
    c.rect(side, y0, 1, min(y1 - y0, dark), ramp, shade + 1)
    c.rect(x0, y0, x1 - x0, 2, ramp, shade + 2)
    for x, y, w, h in ((x0, y0 - 1, x1 - x0, 1), (x0, y0, 1, y1 - y0), (x1 - 1, y0, 1, y1 - y0),
                       (x0, y1 - 1, x1 - x0, 1)):
        c.rect(x, y, w, h, "ink", 0)


def grass(c: Canvas, scene, *, span, y, ramp="moss", cover=0.8, drop=(4, 9), seed=0) -> None:
    """Clumps that hang over the top edge, with blades above; cover leaves bare stretches."""
    rng = random.Random(f"{scene.seed}-{seed}")
    x, end = span[0] - 1, span[1]
    while x < end:
        wide, deep = rng.randint(7, 13), rng.randint(*drop)
        if rng.random() < cover:
            for i in range(wide):
                if x + i > end:
                    break
                low = max(2, round(deep * (1 - abs((i + 0.5) / wide * 2 - 1) ** 2.2)))
                for j in range(-1, low):
                    c.set(x + i, y + j, ramp, 4 if j < 0 else 3 if j < low * 0.42 else
                          2 if j < low - 1 else 1)
                c.set(x + i, y + low, "ink", 0)
            if rng.random() < 0.6 and x + wide < end:
                for k, (lean, tall) in enumerate(((-2, 3), (0, 5), (2, 4))):
                    mid = x + wide // 2 + lean
                    c.line(mid, y - 1, mid + (lean > 0) - (lean < 0), y - tall, ramp, 2 + k)
        x += wide - 1


def wall(c: Canvas, scene, *, box, ramp="wall", arches=(), broken=8, seed=0) -> None:
    """A ruined wall behind the play layer; arches as [middle, top, width]."""
    x0, y0, x1, y1 = box
    rng = random.Random(f"{scene.seed}-{seed}")
    piece = c.new()
    bricks(piece, box, rng, ramp, 1, 999)
    for y in range(y0, y1):          # joints are a dark shade here, not ink: less contrast
        for x in range(max(0, x0), min(c.width, x1)):
            if piece.get(x, y) == ("ink", 0):
                piece.set(x, y, ramp, 0)
    for mid, top, width in arches:
        r = width / 2
        for y in range(int(top - 5), y1):
            for x in range(int(mid - r - 5), int(mid + r) + 6):
                up = max(0.0, top + r - y - 0.5)
                d = math.hypot(x + 0.5 - mid, up)
                if d < r:
                    if 0 <= x < c.width and 0 <= y < c.height:
                        piece.rows[y][x] = None
                elif d < r + 5 and x0 <= x < x1:
                    turn = math.degrees(math.atan2(up, x + 0.5 - mid)) / 18 if up else y / 7
                    joint = turn % 1 < 0.16
                    piece.set(x, y, ramp, 0 if joint or d > r + 4 else 3 if d < r + 1 else 2)
    cut = 0
    for x in range(max(0, x0), min(c.width, x1)):
        if x % 7 == 0:
            cut = max(0, min(broken, cut + rng.choice((-4, -3, 0, 3, 4))))
        for y in range(max(0, y0), y0 + cut):
            piece.rows[y][x] = None
        if piece.get(x, y0 + cut):
            piece.set(x, y0 + cut, ramp, 3)
    c.blit(piece)


# ---------------------------------------------------------------- props

def banner(c: Canvas, scene, *, at, size=(15, 40), ramp="red", trim="gold") -> None:
    x, y, (wide, tall) = *at, size
    c.rect(x - 2, y - 2, wide + 4, 2, trim, 1)
    for j in range(tall):
        fold = int(math.sin(j * 0.28 + 1) * 2.4)
        for i in range(wide):
            if j > tall - 7 and abs(i - wide / 2 + 0.5) < (j - tall + 7) * 0.8:
                continue
            c.set(x + i, y + j, ramp, 2 - (i < 3 or i > wide - 3) - ((i + fold) % 6 == 0))
    cx, cy = x + wide // 2, y + tall // 2 - 3
    c.ball(cx + 0.5, cy + 0.5, 3.6, 3.6, trim, [2])
    c.ball(cx + 0.5, cy + 0.5, 1.6, 1.6, ramp, [1])
    c.rect(cx, cy - 7, 1, 4, trim, 2)
    c.rect(cx, cy + 5, 1, 4, trim, 2)


def lamp(c: Canvas, scene, *, at, post=0, chain=0, metal="stone", glow="gold") -> None:
    """A lantern with its middle at `at`, on a post or hanging from a chain."""
    x, y = at[0], at[1] - 3
    if post:
        c.rect(x - 1, y + 8, 3, post, "ink", 0)
        c.rect(x, y + 8, 1, post, metal, 3)
        c.rect(x - 3, y + 6 + post, 7, 3, "ink", 0)
        c.rect(x - 2, y + 7 + post, 5, 1, metal, 3)
    for j in range(chain):
        c.rect(x - 1, y - 6 - j, 3, 1, "ink", 0)
        c.set(x, y - 6 - j, metal, 3 if j % 3 else 1)
    c.rect(x - 4, y - 1, 9, 10, "ink", 0)
    c.poly([(x - 5, y), (x + 0.5, y - 5), (x + 6, y)], "ink", 0)
    c.rect(x - 3, y, 7, 8, glow, 1)
    c.rect(x - 2, y + 1, 5, 6, glow, 3)
    c.rect(x - 1, y + 2, 3, 4, glow, 4)
    c.rect(x - 2, y - 2, 5, 1, glow, 2)
    c.set(x, y - 3, glow, 3)


def gem(c: Canvas, scene, *, at, ramp="teal", r=5) -> None:
    piece = c.new(2 * r + 3, 2 * r + 3)
    m = r + 1
    piece.poly([(m, 1), (m + r, m), (m, m + r), (m - r, m)], ramp, 2)
    piece.poly([(m, 1), (m, m + r), (m - r, m)], ramp, 3)
    piece.poly([(m, 2), (m, m), (m - r + 1, m)], ramp, 4)
    piece.outline("ink")
    c.blit(piece, at[0] - m, at[1] - m)


def tree(c: Canvas, scene, *, at, height=60, crown=22, ramp="leaf", bark="brown", seed=0) -> None:
    """A broadleaf tree: leaning trunk, crown of lit clumps over dark ones, leaf notches."""
    rng = random.Random(f"{scene.seed}-{seed}")
    piece = c.new()
    x, y = at
    side = 1 if scene.sun[0] > x else -1
    top = y - height + crown
    piece.poly([(x - 5, y), (x - 2, y - 8), (x - 2, top), (x + 3, top), (x + 3, y - 8),
                (x + 7, y)], bark, 1)
    piece.rect(x + (2 if side > 0 else -2), top, 1, y - top - 6, bark, 3)
    clumps = [(x + math.cos(a) * crown * 0.62, top + math.sin(a) * crown * 0.42,
               crown * rng.uniform(0.42, 0.55)) for a in
              (i * math.tau / 7 + rng.random() * 0.5 for i in range(7))] + [
        (x, top - crown * 0.35, crown * 0.6), (x + side * crown * 0.3, top - crown * 0.5,
                                                crown * 0.45)]
    for cx, cy, r in sorted(clumps, key=lambda k: -k[1]):
        piece.ball(cx, cy, r, r * 0.86, ramp, [1, 2, 3, 4], (side * 0.5, -0.8))
        for _ in range(int(r * 1.6)):
            a, d = rng.uniform(0, math.tau), rng.uniform(0.3, 0.95) * r
            px, py = cx + math.cos(a) * d, cy + math.sin(a) * d * 0.86
            here = piece.get(px, py)
            if here and here[0] == ramp:
                for q in range(3):
                    piece.set(px + q, py + (q == 1), ramp, here[1] + (1 if here[1] < 3 else -1))
    piece.outline("ink")
    c.blit(piece)


def leaves(c: Canvas, scene, *, at, spread=(-150, -30), count=6, length=34, ramp="ink",
           shade=0) -> None:
    """Big dark blades that frame a corner; keep them to one or two shades."""
    x, y = at
    for i in range(count):
        turn = math.radians(spread[0] + (spread[1] - spread[0]) * i / max(1, count - 1))
        size = length * (0.7 + 0.3 * math.sin(i * 2.4) ** 2)
        bend = (1 if math.cos(turn) > 0 else -1) * 0.9 / size
        px, py, upper, lower = float(x), float(y), [], []
        for step in range(int(size) + 1):       # a blade bows over and tapers to its tip
            wide = size * 0.05 * math.sin(math.pi * min(1, 0.25 + 0.75 * step / size)) + 0.4
            across = (-math.sin(turn) * wide, math.cos(turn) * wide)
            upper.append((px + across[0], py + across[1]))
            lower.append((px - across[0], py - across[1]))
            px, py, turn = px + math.cos(turn), py + math.sin(turn), turn + bend
        c.poly(upper + lower[::-1], ramp, shade)


def shape(c: Canvas, scene, *, at=(0, 0), parts, outline=None, flip=False, size=None) -> None:
    """Any prop of the game's own: parts are drawn in order inside a box of `size`.

    Each part has "c": "ramp:shade" and one of poly [[x, y], ...], rect [x, y, w, h],
    line [x0, y0, x1, y1] or ball [cx, cy, rx, ry] (ball may give "shades", dark to light).
    """
    wide, tall = size or (c.width, c.height)
    piece = c.new(wide, tall)
    side = 0.6 if (scene.sun[0] > at[0] + wide / 2) != flip else -0.6
    for part in parts:
        ramp, level = shade_of(part["c"])
        if "poly" in part:
            piece.poly(part["poly"], ramp, level)
        elif "rect" in part:
            piece.rect(*part["rect"], ramp, level)
        elif "line" in part:
            piece.line(*part["line"], ramp, level)
        elif "ball" in part:
            piece.ball(*part["ball"], ramp, part.get("shades", [level]), (side, -0.7))
        else:
            raise InputError("a part of a shape needs poly, rect, line or ball")
    if outline:
        piece.outline(*shade_of(outline))
    c.blit(piece, *at, flip=flip)


def sprite(c: Canvas, scene, *, kit, at, clip="idle", frame=0, flip=False) -> None:
    """One frame of a sprite_kit.py spec standing at `at` (its pivot), in its own colours."""
    path = scene.folder / kit
    if not path.is_file():
        path = sprite_kit.RECIPES / f"{Path(kit).stem.split('.')[0]}.json"
    spec = read_spec(path)
    spec.setdefault("name", path.stem)
    poses = [(pose, name) for _, pose, name, n in poses_of(spec)[0]
             if n == frame and name in (clip, None)]
    if not poses:
        raise InputError(f"{kit} has no frame {frame} of a clip {clip!r}")
    names = {n: f"{path.stem}/{n}" for n in spec["ramps"]}
    c.ramps.update({names[n]: shades for n, shades in spec["ramps"].items()})
    wide, tall = spec["size"]
    piece = c.new(wide, tall)
    for y, row in enumerate(draw(spec, *poses[0])):
        for x, cell in enumerate(row):
            if cell:
                piece.set(x, y, names[cell[0]], cell[1])
    px, py = spec["pivot"]
    c.blit(piece, at[0] - (wide - 1 - px if flip else px), at[1] - py, flip)


def light(c: Canvas, scene, *, at, r, core=0.42) -> None:
    """A stepped pool: one shade up inside r, two inside the core, dithered only at its rim."""
    for y in range(int(at[1] - r), int(at[1] + r) + 1):
        for x in range(int(at[0] - r), int(at[0] + r) + 1):
            d = math.hypot(x + 0.5 - at[0], (y + 0.5 - at[1]) * 1.1) / r
            here = c.get(x, y)
            if d >= 1 or not here or here[0] == "ink" or "/" in here[0]:
                continue
            c.shift(x, y, (d < core) + (d < 0.8 or dither(x, y, (1 - d) / 0.2)))


KINDS = {"ground": ground, "grass": grass, "wall": wall, "banner": banner, "lamp": lamp,
         "gem": gem, "tree": tree, "leaves": leaves, "shape": shape, "sprite": sprite,
         "light": light}
