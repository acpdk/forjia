"""What vector_scene.py can draw. Not a command. Every function returns SVG text.

Shapes are smooth closed curves with one gradient towards the haze, a second flat tone for form
and a lit edge towards the light. Nothing is outlined unless the scene says so.
"""

from __future__ import annotations

import math
import random
import re

from sprite_sheet import InputError

COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
UNSAFE = re.compile(r"<\s*(script|foreignObject|iframe|image|!)|\bon\w+\s*=|href\s*=\s*[\"'](?!#)",
                    re.I)


def num(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def smooth(points, closed: bool = True, pull: float = 1.0) -> str:
    """A curve through every point (Catmull-Rom as Bezier); pull 0 gives straight lines."""
    n = len(points)
    if n < 3:
        raise InputError("a curve needs three or more points")

    def at(i):
        return points[i % n] if closed else points[max(0, min(n - 1, i))]
    out = [f"M{num(points[0][0])} {num(points[0][1])}"]
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        k = pull / 6
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        out.append("C" + " ".join(num(v) for p in (c1, c2, p2) for v in p))
    return "".join(out) + ("Z" if closed else "")


def path(d: str, fill: str, extra: str = "") -> str:
    return f'<path d="{d}" fill="{fill}"{" " + extra if extra else ""}/>'


class Scene:
    """What the drawing functions share: size, light, seed and the gradients they define."""

    def __init__(self, spec: dict) -> None:
        self.width, self.height = spec["size"]
        self.sun, self.seed = spec.get("sun", [self.width / 2, 0]), spec.get("seed", 1)
        self.defs: list[str] = []

    def rng(self, seed) -> random.Random:
        return random.Random(f"{self.seed}-{seed}")

    def side(self, x: float) -> int:
        return 1 if self.sun[0] > x else -1

    def fade(self, stops, box=(0, 0, 0, 1), units="objectBoundingBox") -> str:
        """A linear gradient from [[offset, colour, opacity?], ...]; returns its url()."""
        rows = "".join(f'<stop offset="{s[0]}" stop-color="{s[1]}"'
                       + (f' stop-opacity="{s[2]}"' if len(s) > 2 else "") + "/>" for s in stops)
        name = f"g{len(self.defs)}"
        x1, y1, x2, y2 = box
        self.defs.append(f'<linearGradient id="{name}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                         f'gradientUnits="{units}">{rows}</linearGradient>')
        return f"url(#{name})"

    def radial(self, colour: str, opacity: float) -> str:
        name = f"g{len(self.defs)}"
        self.defs.append(
            f'<radialGradient id="{name}"><stop offset="0" stop-color="{colour}" '
            f'stop-opacity="{opacity}"/><stop offset="0.45" stop-color="{colour}" '
            f'stop-opacity="{opacity * 0.4:.3f}"/><stop offset="1" stop-color="{colour}" '
            'stop-opacity="0"/></radialGradient>')
        return f"url(#{name})"


# ---------------------------------------------------------------- air and light

def sky(s: Scene, *, stops) -> str:
    return f'<rect width="{s.width}" height="{s.height}" fill="{s.fade(stops)}"/>'


def disc(s: Scene, *, at=None, r, colour) -> str:
    x, y = at or s.sun
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{colour}"/>'


def glow(s: Scene, *, at=None, r, colour, opacity=0.8) -> str:
    x, y = at or s.sun
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{s.radial(colour, opacity)}"/>'


def cloud(s: Scene, *, at, width, colour, light, seed=0) -> str:
    """A flat-based cloud: rounded lobes in two tones."""
    rng, (cx, base) = s.rng(seed), at
    n = max(4, int(width / 70))
    lobes = []
    for i in range(n):
        u = (i + 0.5) / n * 2 - 1
        r = width * (0.07 + 0.11 * (1 - abs(u)) * rng.uniform(0.7, 1.2))
        lobes.append((cx + u * width * 0.42, base - r * 0.7, r))
    clip = f"c{len(s.defs)}"
    s.defs.append(f'<clipPath id="{clip}"><rect x="{cx - width}" y="0" width="{2 * width}" '
                  f'height="{base}"/></clipPath>')
    foot = f'<rect x="{num(cx - width / 2)}" y="{num(base - width * 0.07)}" ' \
           f'width="{num(width)}" height="{num(width * 0.07)}" rx="{num(width * 0.035)}" ' \
           f'fill="{colour}"/>'
    dark = "".join(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{light}"/>'
                   for x, y, r in lobes)
    side = s.side(cx)
    lit = "".join(f'<circle cx="{num(x - side * r * 0.16)}" cy="{num(y + r * 0.2)}" '
                  f'r="{num(r * 0.95)}" fill="{colour}"/>' for x, y, r in lobes)
    return f'<g clip-path="url(#{clip})">{dark}{lit}</g>{foot}'


def shafts(s: Scene, *, colour, count=5, spread=(60, 120), length=1100, width=90, opacity=0.35,
           seed=0) -> str:
    """Beams from the sun's side of the frame top; degrees, 90 is straight down."""
    rng, out = s.rng(seed), []
    for i in range(count):
        turn = math.radians(spread[0] + (spread[1] - spread[0]) * (i + rng.random() * 0.7) / count)
        far, wide = length * rng.uniform(0.7, 1), width * rng.uniform(0.4, 1.2)
        dx, dy = math.cos(turn), math.sin(turn)
        x, y = s.sun[0] + dx * s.sun[1] * 1.6, -30.0
        ends = [(x - dy * wide * 0.4, y), (x + dy * wide * 0.4, y),
                (x + dx * far + dy * wide, y + dy * far), (x + dx * far - dy * wide, y + dy * far)]
        paint = s.fade([[0, colour, opacity], [1, colour, 0]],
                       (num(x), num(y), num(x + dx * far), num(y + dy * far)), "userSpaceOnUse")
        out.append(path("M" + "L".join(f"{num(a)} {num(b)}" for a, b in ends) + "Z", paint))
    return f'<g style="mix-blend-mode:screen">{"".join(out)}</g>'


def motes(s: Scene, *, box, count=40, r=(1.5, 5), colour, opacity=0.8, seed=0) -> str:
    rng, (x0, y0, x1, y1) = s.rng(seed), box
    return "".join(
        f'<circle cx="{num(rng.uniform(x0, x1))}" cy="{num(rng.uniform(y0, y1))}" '
        f'r="{num(rng.uniform(*r))}" fill="{colour}" '
        f'opacity="{rng.uniform(0.25, 1) * opacity:.2f}"/>'
        for _ in range(count))


def haze(s: Scene, *, rows, colour, opacity=0.7) -> str:
    """A band of mist that is thickest at its lower row."""
    top, low = rows
    paint = s.fade([[0, colour, 0], [0.7, colour, opacity], [1, colour, 0]])
    return f'<rect y="{top}" width="{s.width}" height="{low - top}" fill="{paint}"/>'


# ---------------------------------------------------------------- land

def ridge(s: Scene, *, points, colour, to=None, lip=None, lip_width=10, straight=False) -> str:
    """Land under a curve through `points`; `to` is its colour at the bottom, `lip` its lit edge."""
    pull = 0 if straight else 1
    top = smooth(points, closed=False, pull=pull)
    close = f"L{points[-1][0]} {s.height}L{points[0][0]} {s.height}Z"
    fill = s.fade([[0, colour], [1, to]]) if to else colour
    out = path(top + close, fill)
    if lip:
        low = [(x, y + lip_width * (0.7 + 0.5 * math.sin(i * 1.9)))
               for i, (x, y) in enumerate(points)][::-1]
        out += path(top + "L" + smooth(low, closed=False, pull=pull)[1:] + "Z", lip)
    return out


def height_at(points, x: float) -> float:
    """The height of a ridge's curve at x, close enough to stand things on it."""
    for i in range(len(points) - 1):
        (x0, y0), (x1, y1) = points[i], points[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / ((x1 - x0) or 1)
            before, after = points[max(0, i - 1)][1], points[min(len(points) - 1, i + 2)][1]
            m0, m1 = (y1 - before) / 2, (after - y0) / 2
            return ((2 * t**3 - 3 * t**2 + 1) * y0 + (t**3 - 2 * t**2 + t) * m0
                    + (3 * t**2 - 2 * t**3) * y1 + (t**3 - t**2) * m1)
    return points[0][1] if x < points[0][0] else points[-1][1]


def trunks(s: Scene, *, trees, base, colour, light=None, to=None, branch=True, seed=0) -> str:
    """Tall trees that leave the frame: trees as [x, width, lean]; roots flare at `base`."""
    out = []
    for i, (x, w, lean) in enumerate(trees):
        rng = s.rng(f"{seed}-{i}")
        mid = base * rng.uniform(0.35, 0.55)
        bow = w * rng.uniform(-0.35, 0.35)
        left = [(x - w * 1.25, base + 10), (x - w * 0.62, base - w * 0.75),
                (x - w * 0.42 + bow, mid), (x - w * 0.36 + lean, -40)]
        right = [(x + w * 0.36 + lean, -40), (x + w * 0.42 + bow, mid),
                 (x + w * 0.62, base - w * 0.75), (x + w * 1.25, base + 10)]
        body = smooth(left, closed=False) + "L" + smooth(right, closed=False)[1:] + "Z"
        fill = s.fade([[0, colour], [1, to]], (0, 0, 0, base), "userSpaceOnUse") if to else colour
        limbs = ""
        if branch:
            for side, y in ((-1, mid * rng.uniform(0.5, 0.8)), (1, mid * rng.uniform(0.7, 1.1))):
                a, reach = x + bow * 0.8 + side * w * 0.1, w * rng.uniform(2, 3.2)
                limbs += path(
                    f"M{num(a)} {num(y + w * 0.5)}Q{num(a + side * reach * 0.6)} {num(y)} "
                    f"{num(a + side * reach)} {num(y - reach * 0.75)}"
                    f"Q{num(a + side * reach * 0.45)} "
                    f"{num(y - w * 0.3)} {num(a)} {num(y - w * 0.1)}Z", fill)
        out.append(limbs + path(body, fill))
        if light:
            q = s.side(x)
            edge = right if q > 0 else left[::-1]
            inner = [(px - q * w * k, py) for (px, py), k in zip(edge, (0.1, 0.16, 0.2, 0.5))]
            out.append(path(smooth(edge, closed=False) + "L"
                            + smooth(inner[::-1], closed=False)[1:] + "Z", light))
    return "".join(out)


def foliage(s: Scene, *, at, size, colour, light=None, shade=None, lobes=11, hang=False, spots=True,
            seed=0) -> str:
    """A leaf mass of round lobes, `size` [width, height]; hang puts its flat side on top."""
    rng, (cx, cy), (w, h) = s.rng(seed), at, size
    ring = []
    for i in range(lobes):
        a = math.tau * i / lobes + rng.uniform(-0.15, 0.15)
        r = min(w, h) * rng.uniform(0.2, 0.32)
        ring.append((cx + math.cos(a) * (w / 2 - r * 0.7), cy + math.sin(a) * (h / 2 - r * 0.7), r))

    def circles(dx, dy, grow, fill, rows):
        return f'<g fill="{fill}">' + "".join(
            f'<circle cx="{num(x + dx * r)}" cy="{num(y + dy * r)}" r="{num(r * grow)}"/>'
            for x, y, r in rows) + "</g>"
    core = f'<ellipse cx="{cx}" cy="{cy}" rx="{num(w * 0.4)}" ry="{num(h * 0.38)}" fill="{{}}"/>'
    out = circles(0, 0, 1, shade or colour, ring) + core.format(colour)
    out += circles(0, -0.12 if not hang else 0.0, 0.93, colour, ring) if shade else ""
    if light:
        q = s.side(cx)
        for x, y, r in sorted(ring, key=lambda k: -abs(k[0] - cx)):
            if (x - cx) * q > -w * 0.2:    # a rim on the light's side; the next lobe overlaps it
                out += f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r * 0.93)}" fill="{light}"/>'
                out += f'<circle cx="{num(x - q * r * 0.09)}" cy="{num(y + r * 0.09)}" ' \
                       f'r="{num(r * 0.86)}" fill="{colour}"/>'
        if spots:
            for _ in range(lobes * 2):
                x, y = cx + rng.uniform(-0.36, 0.36) * w, cy + rng.uniform(-0.36, 0.3) * h
                out += leaf(x, y, rng.uniform(9, 17), rng.uniform(-50, 50), light, 0.7)
    return out


def leaf(x, y, size, turn, colour, opacity=1.0) -> str:
    k = size / 2
    return f'<path d="M{num(-size)} 0Q0 {num(-k)} {num(size)} 0Q0 {num(k)} {num(-size)} 0Z" ' \
           f'transform="translate({num(x)} {num(y)}) rotate({num(turn)})" fill="{colour}" ' \
           f'opacity="{opacity}"/>'


def grass(s: Scene, *, points, span, colours, size=(26, 60), step=14, seed=0) -> str:
    """Curved blades along a ridge's `points`; a colour per blade from `colours`."""
    rng, x, out = s.rng(seed), span[0], []
    while x < span[1]:
        y, tall = height_at(points, x) + 6, rng.uniform(*size)
        bend, wide = rng.uniform(-0.55, 0.55) * tall, tall * 0.09 + 1.5
        out.append(path(f"M{num(x - wide)} {num(y)}Q{num(x - wide * 0.4)} {num(y - tall * 0.6)} "
                        f"{num(x + bend)} {num(y - tall)}Q{num(x + wide)} {num(y - tall * 0.5)} "
                        f"{num(x + wide)} {num(y)}Z", rng.choice(colours)))
        x += step * rng.uniform(0.3, 1.7)
    return "".join(out)


def fern(s: Scene, *, at, length=200, turns=(-140, -110, -75, -45), colour, light=None,
         seed=0) -> str:
    """Arched fronds from one point; turns in degrees, -90 is up."""
    rng, out = s.rng(seed), []
    for i, turn in enumerate(turns):
        size = length * rng.uniform(0.8, 1.1)
        a, side = math.radians(turn), 1 if math.cos(math.radians(turn)) > 0 else -1
        x, y, steps, spine = at[0], at[1], 16, []
        fill = light if light and i % 2 else colour
        for _ in range(steps):
            spine.append((x, y, a))
            x, y, a = x + math.cos(a) * size / steps, y + math.sin(a) * size / steps, \
                a + side * 0.085
        out.append(f'<path d="{smooth([p[:2] for p in spine[:-2]], closed=False)}" fill="none" '
                   f'stroke="{fill}" stroke-width="{num(size * 0.018)}" stroke-linecap="round"/>')
        for k, (px, py, turn_at) in enumerate(spine[2:-1], 2):
            wide = size * 0.15 * math.sin(math.pi * (k / steps) ** 0.7)
            for q in (-1, 1):
                b = turn_at + q * 1.05
                out.append(leaf(px + math.cos(b) * wide, py + math.sin(b) * wide, max(2, wide),
                                math.degrees(b), fill))
    return "".join(out)


def mushroom(s: Scene, *, at, size=100, cap, cap_shade, stem="#f6e3c8", stem_shade="#c9a99a",
             spot="#fff3dc", lean=0) -> str:
    """A cap on a stem with gills in shadow, spots and a lit edge; `size` is its height."""
    q = s.side(at[0])
    body = (
        path("M-13 0C-15 -30 -9 -50 -9 -66L9 -66C9 -50 15 -30 13 0Z", stem)
        + path("M-13 0C-15 -30 -9 -50 -9 -66L-2 -66C-3 -45 -5 -25 -3 0Z", stem_shade)
        + '<ellipse cy="-62" rx="44" ry="10" fill="' + stem_shade + '"/>'
        + path("M-52 -60C-50 -88 -28 -106 0 -106C28 -106 50 -88 52 -60C34 -68 -34 -68 -52 -60Z",
               cap)
        + path("M-52 -60C-51 -74 -46 -84 -38 -92C-34 -80 -10 -72 52 -60C34 -68 -34 -68 -52 -60Z",
               cap_shade)
        + path("M2 -102C24 -102 40 -90 46 -74C36 -88 20 -96 2 -102Z", spot, 'opacity="0.75"')
        + "".join(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r * 0.8}" fill="{spot}"/>'
                  for x, y, r in ((-20, -88, 6), (4, -80, 8), (26, -76, 5), (-36, -74, 4))))
    k = size / 106
    return f'<g transform="translate({at[0]} {at[1]}) rotate({lean}) scale({q * k:.3f} ' \
           f'{k:.3f})">{body}</g>'


# ---------------------------------------------------------------- the game's own drawings

def art(s: Scene, *, svg, at=(0, 0), scale=1.0, turn=0, flip=False, opacity=1.0) -> str:
    """The game's own drawing: SVG elements as text, or a list of lines; 0, 0 is its anchor."""
    text = "".join(svg) if isinstance(svg, list) else svg
    if UNSAFE.search(text):
        raise InputError("art takes plain SVG shapes: no scripts, images, events or outside links")
    return f'<g transform="translate({at[0]} {at[1]}) rotate({turn}) ' \
           f'scale({-scale if flip else scale} {scale})" opacity="{opacity}">{text}</g>'


KINDS = {"sky": sky, "disc": disc, "glow": glow, "cloud": cloud, "shafts": shafts, "motes": motes,
         "haze": haze, "ridge": ridge, "trunks": trunks, "foliage": foliage, "grass": grass,
         "fern": fern, "mushroom": mushroom, "art": art}
