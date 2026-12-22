"""Backdrop kinds of pixel_scene.py: sky, sun, stars, clouds, mountains, trees, sea, mist.

Not a command. Every function draws on a canvas; `scene` holds the sun and the seed. Shapes are
flat clusters of two to four shades with the lit side towards the sun; dithering appears only
where two bands of sky or mist meet.
"""

from __future__ import annotations

import math
import random

from pixel_canvas import Canvas, dither


def sky(c: Canvas, scene, *, ramp="sky", stops, blend=9) -> None:
    """Bands of the ramp from the top; stops are the rows where each next shade begins."""
    for y in range(c.height):
        band = sum(y >= s for s in stops)
        gap = stops[band] - y if band < len(stops) else blend + 1
        for x in range(c.width):
            c.set(x, y, ramp, band + (gap <= blend and dither(x, y, 1 - gap / (blend + 1))))


def sun(c: Canvas, scene, *, r=31, ramp="sky", shade=8, halo=(44, 58), slices=True) -> None:
    """A disc at the scene's sun; each halo ring lifts the sky one shade."""
    x0, y0 = scene.sun
    for ring in halo:
        for y in range(int(y0 - ring), int(y0 + ring) + 1):
            for x in range(int(x0 - ring), int(x0 + ring) + 1):
                d = math.hypot(x + 0.5 - x0, y + 0.5 - y0)
                if d <= ring and (d < ring - 5 or (x + y) % 2):
                    c.shift(x, y, 1)
    c.ball(x0, y0, r, r, ramp, [shade])
    for y in range(int(y0) + 2, int(y0 + r) + 1) if slices else ():
        if (y - int(y0)) % 8 <= (y - y0) // 12:
            for x in range(int(x0 - r) - 1, int(x0 + r) + 2):
                if c.get(x, y) == (ramp, shade):
                    c.set(x, y, ramp, shade - 1)


def stars(c: Canvas, scene, *, count=40, below=70, ramp="sky", shade=7) -> None:
    rng = random.Random(scene.seed)
    for i in range(count):
        x, y = rng.randrange(c.width), int(rng.random() ** 1.5 * below)
        c.set(x, y, ramp, shade)
        if i % 8 == 0:
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.set(x + a, y + b, ramp, shade - 2)


def cloud(c: Canvas, scene, *, at, width, shades, seed=0, ramp="sky", tall=1.0) -> None:
    """A pile of puffs on a flat base; at is the middle of the base, shades dark to light."""
    rng = random.Random(f"{scene.seed}-{seed}")
    cx, base = at
    side = 1 if scene.sun[0] > cx else -1
    mass, lean, puffs = set(), rng.uniform(-0.3, 0.3), []
    for i in range(max(4, width // 11)):
        u = (i + 0.5) / max(4, width // 11) * 2 - 1
        r = 2.5 + (1 - abs(u)) ** 0.6 * width * 0.09 * rng.uniform(0.7, 1.25)
        off = min(1, abs(u + lean * (1 - abs(u))))
        lift = (1 - off ** 2.6) * width * 0.17 * tall * (0.35 + 0.65 * rng.random())
        for x0, y0, q in ((cx + u * width * 0.5, base - lift, r),
                          (cx + u * width * 0.48, base - lift * 0.45, r * 1.1),
                          (cx + u * width * 0.5, base - 1, 3)):
            puffs.append((x0, y0, q))
            for y in range(int(y0 - q), int(base)):
                for x in range(int(x0 - q), int(x0 + q) + 1):
                    if (x + 0.5 - x0) ** 2 + (y + 0.5 - y0) ** 2 <= q * q:
                        mass.add((x, y))
    # light follows the outline: a thin bright rim, a middle band, then the body
    for x, y in mass:
        level = 2 if (x + side * 2, y - 2) not in mass else 1 if (x + side * 5, y - 6) \
            not in mass else 0
        c.set(x, y, ramp, shades[level])
    for x0, y0, q in puffs:          # inner puffs catch the light on their upper edge
        for turn in range(0, 100, 3) if q > 6 and rng.random() < 0.5 else ():
            a = math.radians(turn)
            x, y = x0 + side * math.cos(a) * (q - 1), y0 - math.sin(a) * (q - 1)
            for k in range(1 + (20 < turn < 80)):
                if (int(x + side * 5), int(y - 6)) in mass and (int(x), int(y + k)) in mass:
                    c.set(x, y + k, ramp, shades[1])
    for k in range(4):
        left = cx - width * 0.55 + rng.random() * width * 0.7
        c.rect(left, base + k * 2, width * (0.4 - 0.08 * k), 1, ramp, shades[0])


def mountains(c: Canvas, scene, *, ramp, peaks, base, haze=30) -> None:
    """Peaks as [x, y, slope]: one lit and one shaded face each, ribs, and haze up to base."""
    for x in range(c.width):
        tops = []
        for i, (px, py, slope) in enumerate(peaks):
            rough = (math.sin(x * 0.31 + i * 2) + math.sin(x * 0.13 + i)) * 1.3 \
                + ((x * 7 + i * 13) % 5 > 3)
            tops.append((py + abs(x - px) * slope + rough * min(1, abs(x - px) / 6), i))
        top, i = min(tops)
        px, py, slope = peaks[i]
        for y in range(max(0, int(top)), c.height):
            d = y - py
            spine = px + math.sin(d * 0.22 + i) * d * 0.16 + ((d * 5) % 7 - 3) * 0.5 \
                + d * 0.12 * (1 if i % 2 else -1)
            lit = x > spine if scene.sun[0] > px else x < spine
            rib = abs(x - spine) / (slope * 4 + 4 + d * 0.22)
            shade = 2 if lit else 1
            if d > 8 and rib % 2 > (1.35 if lit else 1.5):
                shade -= 1
            if lit and y - top < 1.5:
                shade = 3
            if y > base - haze and dither(x, y, (y - base + haze) / haze):
                shade = min(3, shade + 1)
            c.set(x, y, ramp, shade)


def pine(c: Canvas, x, base, height, ramp, shade) -> None:
    c.rect(x, base - 3, 1, 4, ramp, shade)
    tiers = max(3, height // 6)
    for t in range(tiers):
        top, tall = base - height + t * (height - 4) / tiers, height / tiers + 3
        reach = (2 + t * 1.35) * height / 34 + 1.2
        for j in range(int(tall)):
            half = reach * (j + 1) / tall + ((j + t) % 3 == 2)
            for i in range(-round(half), round(half) + 1):
                c.set(x + i, int(top + j), ramp, shade + (i > half * 0.35 and j < tall * 0.7))


def forest(c: Canvas, scene, *, ramp, shade=1, base, heights=(16, 30), step=8, seed=0) -> None:
    """A line of pines on rolling ground; the ground under it takes the next darker shade."""
    rng = random.Random(f"{scene.seed}-{seed}")

    def ground(x):
        return base + round(math.sin(x * 0.03 + seed) * 4)
    x = -4
    while x < c.width + 4:
        pine(c, x, ground(x), rng.randint(*heights), ramp, shade)
        x += rng.randint(max(1, step - 2), step + 3)
    for x in range(c.width):
        c.rect(x, ground(x) - 1, 1, c.height - ground(x) + 1, ramp, shade - 1)


def hills(c: Canvas, scene, *, ramp, shade=1, base, rise=12, wave=0.02, seed=0, trees=0) -> None:
    """Rounded hills with a lit lip; trees puts that many round bushes on the ridge."""
    rng = random.Random(f"{scene.seed}-{seed}")

    def top(x):
        return base - rise * (0.5 + 0.35 * math.sin(x * wave + seed * 1.7)
                              + 0.15 * math.sin(x * wave * 2.7 + seed))
    for _ in range(trees):
        x, r = rng.randrange(c.width), rng.randint(4, 9)
        c.ball(x, top(x) - r * 0.4, r, r * 1.05, ramp, [shade - 1, shade, shade + 1],
               (0.5 if scene.sun[0] > x else -0.5, -0.8))
    for x in range(c.width):
        y0 = int(top(x))
        for y in range(y0, c.height):
            c.set(x, y, ramp, shade + (y - y0 < 2) - (y - y0 > 9 + 3 * math.sin(x * 0.17)))


def sea(c: Canvas, scene, *, ramp="sea", top, sparkle=5) -> None:
    """Flat water: darker towards the viewer, broken streaks, and the sun's path."""
    rng = random.Random(scene.seed)
    depth = max(1, c.height - top)
    for y in range(top, c.height):
        t = (y - top) / depth
        body = max(1, 3 - int(t * 6))
        c.rect(0, y, c.width, 1, ramp, body)
        for _ in range(int(2 + 5 * (1 - t))):
            size = rng.randint(3, int(8 + 26 * t))
            c.rect(rng.randrange(-8, c.width), y, size, 1, ramp, body + rng.choice((-1, 1)))
        if (y - top) % 2 == 0:
            for _ in range(int(sparkle)):
                x = scene.sun[0] + rng.gauss(0, 6 + 34 * t)
                c.rect(x, y, rng.randint(2, int(4 + 10 * t)), 1, ramp, len(c.ramps[ramp]) - 1)
    c.rect(0, top, c.width, 1, ramp, len(c.ramps[ramp]) - 2)


def mist(c: Canvas, scene, *, rows, by=1, most=0.75) -> None:
    """Lifts what is already drawn by shades, more towards the lower row."""
    top, low = rows
    for y in range(max(0, top), min(c.height, low)):
        for x in range(c.width):
            t = (y - top) / (low - top) + 0.12 * math.sin(x * 0.05) + 0.08 * math.sin(x * 0.13)
            if dither(x, y, min(most, t * most)):
                c.shift(x, y, by)


KINDS = {"sky": sky, "sun": sun, "stars": stars, "cloud": cloud, "mountains": mountains,
         "forest": forest, "hills": hills, "sea": sea, "mist": mist}
