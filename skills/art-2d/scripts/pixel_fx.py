#!/usr/bin/env python3
"""Draw animated pixel-art effects from one command.

  python pixel_fx.py explosion --out art/fx/explosion --preview explosion.png
  python pixel_fx.py slash --colour "#8fe6ff" --size 48 --out art/fx/slash
  python pixel_fx.py list

Kinds: explosion, hit, slash, smoke, dust, splash, sparkle, heal (played once), fire, magic
(loops). Every effect uses solid pixels in five shades and breaks up instead of fading, so it
matches pixel art. Writes one PNG per frame, a sheet and its JSON like sprite_kit.py's (clip with
frames, speed and loop, pivot: the centre, or the bottom centre for fire, smoke, dust and splash).

Shape: --size (canvas, 16-128), --frames, --seed (another one of the same kind), --colour, or
--palette (docs/style-bible.md or "#rrggbb,...") to snap every shade. Prints one JSON object.
--dry-run writes nothing. Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

import sprite_styles
import style_console
from pixel_sprite import rgba
from sprite_sheet import HEX, InputError, nearest, ramp, read_allowed, save, sheet_files

TAU = 2 * math.pi
# kind: (frames, frames per second, loop, colour, pivot at the bottom)
KINDS = {"explosion": (9, 14, False, "#f28a2e", False), "hit": (5, 18, False, "#ffd75e", False),
         "slash": (6, 18, False, "#a9d8f5", False), "smoke": (8, 10, False, "#9aa3b2", True),
         "dust": (6, 13, False, "#cdb48a", True), "splash": (7, 14, False, "#4fa3e0", True),
         "sparkle": (7, 12, False, "#ffe27a", False), "heal": (8, 11, False, "#5fd97a", False),
         "fire": (8, 11, True, "#f28a2e", True), "magic": (8, 11, True, "#a06cf0", False)}


class Canvas:
    """Heat 0-1 per pixel, in units where the canvas spans -1 to 1 and Y points up."""

    def __init__(self, size: int, finer: int = 1) -> None:
        self.pixel = 2 / size  # the smallest mark, also when the canvas is drawn finer
        self.size = size = size * finer
        self.heat = [[0.0] * size for _ in range(size)]

    def each(self, box=None):
        size = self.size
        x0, y0, x1, y1 = box or (-1, -1, 1, 1)
        for py in range(max(0, int((1 - y1) / 2 * size) - 1),
                        min(size, int((1 - y0) / 2 * size) + 2)):
            for px in range(max(0, int((x0 + 1) / 2 * size) - 1),
                            min(size, int((x1 + 1) / 2 * size) + 2)):
                yield px, py, (px + 0.5) / size * 2 - 1, 1 - (py + 0.5) / size * 2

    def ball(self, cx, cy, r, heat, hole=0.0, shade=0.5) -> None:
        """A lit ball; hole (0-1) opens it from the lower right, which makes a puff break up."""
        if r <= 0.5 / self.size:
            return
        for px, py, x, y in self.each((cx - r, cy - r, cx + r, cy + r)):
            u, v = (x - cx) / r, (y - cy) / r
            if u * u + v * v > 1:
                continue
            if hole and math.hypot(u - 0.45 * (1 - hole), v + 0.45 * (1 - hole)) < hole * 1.12:
                continue
            value = heat * (1 - shade * (0.5 + 0.5 * (u * 0.6 - v * 0.8)))
            self.heat[py][px] = max(self.heat[py][px], value)

    def line(self, ax, ay, bx, by, wide, heat) -> None:
        """A streak that narrows to its far end."""
        length = math.hypot(bx - ax, by - ay) or 1e-6
        for px, py, x, y in self.each((min(ax, bx) - wide, min(ay, by) - wide,
                                       max(ax, bx) + wide, max(ay, by) + wide)):
            t = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length ** 2
            if 0 <= t <= 1:
                off = abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / length
                if off <= max(wide * (1 - t), 0.6 / self.size):
                    self.heat[py][px] = max(self.heat[py][px], heat * (1 - 0.35 * t))

    def erase(self, cx, cy, r) -> None:
        for px, py, x, y in self.each((cx - r, cy - r, cx + r, cy + r)):
            if math.hypot(x - cx, y - cy) <= r:
                self.heat[py][px] = 0.0

    def star(self, cx, cy, r, heat) -> None:
        """A four-pointed twinkle."""
        for px, py, x, y in self.each((cx - r, cy - r, cx + r, cy + r)):
            u, v = abs(x - cx) / r, abs(y - cy) / r
            if (u ** 0.55 + v ** 0.55) <= 1 or max(u, v) * r < 0.8 / self.size:
                self.heat[py][px] = max(self.heat[py][px], heat)


def ease(t: float) -> float:
    return 1 - (1 - t) ** 3


def draw(kind: str, c: Canvas, t: float, seed: int) -> None:
    """One frame; t runs 0-1 (a loop never reaches 1)."""
    rng = random.Random(f"{kind}-{seed}")
    pixel = c.pixel
    if kind == "explosion":
        if t < 0.1:
            c.ball(0, 0, 0.42, 1.0, shade=0.0)
            return
        for _ in range(11):
            a, far, big = rng.random() * TAU, rng.uniform(0.1, 0.5), rng.uniform(0.26, 0.42)
            late = rng.uniform(0, 0.18)
            s = min(1.0, max(0.0, (t - late) / (1 - late)))
            reach = far * (0.5 + 0.9 * ease(s))
            c.ball(math.cos(a) * reach, math.sin(a) * reach + 0.12 * s, big * (0.6 + 0.5 * ease(s)),
                   1.08 - 0.95 * s ** 0.8)
        for _ in range(12):  # the smoke tears open from many places
            a, far = rng.random() * TAU, rng.uniform(0.0, 0.85)
            c.erase(math.cos(a) * far, math.sin(a) * far + 0.12,
                    rng.uniform(0.3, 0.52) * max(0.0, (t - 0.5) / 0.5) ** 0.8)
        for _ in range(9):
            a, fast = rng.random() * TAU, rng.uniform(0.75, 0.98)
            far = fast * ease(t)
            if t < 0.75:
                c.ball(math.cos(a) * far, math.sin(a) * far - 0.2 * t * t, pixel * (1.6 - t), 0.85,
                       shade=0)
    elif kind == "hit":
        fade = 1 - t
        for i in range(8):
            a = TAU * i / 8 + rng.uniform(-0.15, 0.15)
            far = (0.95 if i % 2 else 0.62) * rng.uniform(0.85, 1)
            near = far * ease(t) * 0.85
            tip = far * min(1.0, 0.45 + ease(t))
            c.line(math.cos(a) * near, math.sin(a) * near, math.cos(a) * tip, math.sin(a) * tip,
                   0.13 * fade + 0.02, 1 - 0.45 * t)
        if t < 0.55:
            c.ball(0, 0, 0.34 * (1 - t), 1.0, shade=0)
    elif kind == "slash":
        t = 0.14 + 0.72 * t
        head = 2.3 - 3.6 * ease(min(1.0, t * 1.5))
        tail = 2.3 - 3.6 * max(0.0, (t - 0.18) / 0.82) ** 1.2
        for px, py, x, y in c.each():
            r, a = math.hypot(x + 0.18, y), math.atan2(y, x + 0.18)
            if head <= a <= tail:
                along = (a - head) / max(0.01, tail - head)
                wide = 0.42 * (1 - t * 0.75) * math.sin(math.pi * min(1, along * 0.85 + 0.12))
                inner = 0.98 - wide
                if inner <= r <= 0.98:
                    c.heat[py][px] = 1.0 - 0.75 * (0.98 - r) / max(wide, 0.01) * (0.5 + along / 2)
    elif kind in ("smoke", "dust"):
        for i in range(7 if kind == "smoke" else 8):
            side = rng.uniform(-1, 1)
            late, big = rng.uniform(0, 0.3) * (i > 1), rng.uniform(0.2, 0.32)
            s = max(0.0, (t - late) / (1 - late))
            if kind == "smoke":
                x, y = side * 0.25 * (1 + s), -0.72 + 1.35 * ease(s) * rng.uniform(0.6, 1)
                r = big * (0.55 + 0.75 * s)
            else:
                x, y = side * (0.25 + 0.5 * ease(s)), -0.82 + 0.35 * s * rng.uniform(0.3, 1)
                r = big * (0.85 - 0.35 * s)
            if t >= late:
                c.ball(x, y, r, 0.98 - 0.25 * s, max(0.0, (s - 0.3) / 0.7), 0.62)
    elif kind == "splash":
        for _ in range(12):
            side, up = rng.uniform(-0.8, 0.8), rng.uniform(1.6, 3.1)
            x, y = side * t * 1.1, -0.85 + up * t - 3.0 * t * t
            if y > -0.95:
                r = rng.uniform(0.07, 0.13) * (1 - 0.4 * t)
                c.ball(x, y, r, 1.0, shade=0.6)
                c.ball(x, y + r * 0.9, r * 0.55, 0.9, shade=0.3)
        spread = 0.25 + 0.65 * ease(t)
        for px, py, x, y in c.each((-1, -1, 1, -0.6)):
            d = math.hypot(x / spread, (y + 0.86) / (spread * 0.16))
            if 1 - 0.55 * (1 - t) < d <= 1.0:
                c.heat[py][px] = max(c.heat[py][px], 0.85 - 0.4 * t)
        if t < 0.5:
            c.ball(0, -0.8, 0.3 * (1 - t), 0.75, shade=0.5)
    elif kind in ("sparkle", "heal"):
        turn, order = rng.uniform(0, math.tau), rng.sample(range(7), 7)
        for i in range(7):
            # one in the middle, six around it, so they rarely touch
            angle, away = turn + order[i] * math.tau / 6, 0.62 if order[i] < 6 else 0
            x = away * math.cos(angle) + rng.uniform(-0.07, 0.07)
            y = away * math.sin(angle) + rng.uniform(-0.07, 0.07)
            late = i / 7 * 0.55
            s = (t - late) / 0.49
            if not 0 <= s <= 1:
                continue
            size = math.sin(math.pi * (0.14 + 0.74 * s))
            x, y = ((math.floor(v / pixel) + 0.5) * pixel for v in (x, y if kind == "sparkle"
                    else y * 0.75 - 0.2 + 0.55 * s))
            if kind == "sparkle":
                c.star(x, y, 0.3 * size, 1.0 - 0.3 * s)
            else:  # rising plus signs
                arm = 0.2 * size
                for px, py, u, v in c.each((x - arm, y - arm, x + arm, y + arm)):
                    if min(abs(u - x), abs(v - y)) <= max(arm / 3, pixel * 0.55) \
                            and max(abs(u - x), abs(v - y)) <= arm:
                        c.heat[py][px] = max(c.heat[py][px], 1.0 - 0.45 * s)
    elif kind == "fire":
        grid = [[rng.random() for _ in range(5)] for _ in range(4)]

        def noise(u, v):  # wraps in v, so the flame climbs one whole turn per loop
            i, j = math.floor(u), math.floor(v)
            a, b = u - i, v - j
            a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
            row, above = grid[j % 4], grid[(j + 1) % 4]
            return (row[i % 5] * (1 - a) + row[(i + 1) % 5] * a) * (1 - b) \
                + (above[i % 5] * (1 - a) + above[(i + 1) % 5] * a) * b
        for px, py, x, y in c.each():
            h = (y + 0.98) / 1.9
            sway = x + 0.16 * h * math.sin(TAU * (t - h))
            wide = 0.62 * min(1.0, 0.62 + h * 2.2) * max(0.0, 1 - h) ** 0.75
            if wide <= 0:
                continue
            value = 1.15 - (abs(sway) / wide) ** 1.6 * 0.75 - h * 0.62 \
                + (noise(sway * 2.6 + 2.5, h * 3.2 - 4 * t) - 0.55) * (0.35 + 0.9 * h)
            if value > 0.2 and abs(sway) < wide * 1.15:
                c.heat[py][px] = value
    else:  # magic
        for i in range(3):
            for k in range(7):
                a = TAU * (t / 3 * 1.0 + i / 3) - k * 0.2
                c.ball(math.cos(a) * 0.72, math.sin(a) * 0.72, 0.17 * (1 - k / 7.5), 1.0 - k * 0.12,
                       shade=0.1)
        beat = 0.5 + 0.5 * math.sin(TAU * t)
        c.star(0, 0, 0.42 + 0.16 * beat, 0.95)
        c.ball(0, 0, 0.2 + 0.04 * beat, 0.62 + 0.38 * beat, shade=0.3)
        for _ in range(5):
            s = (rng.random() + t) % 1.0
            a = rng.random() * TAU
            c.ball(math.cos(a) * (0.95 - 0.7 * s), math.sin(a) * (0.95 - 0.7 * s), pixel * 0.9,
                   0.4 + 0.6 * s, shade=0)


def shades(kind: str, colour: str) -> list[str]:
    """Five colours from cold to hot."""
    dark = ramp(colour)
    if kind in ("explosion", "fire"):
        smoke = "#4a4252" if kind == "explosion" else dark[1]
        return [smoke, dark[2], dark[3], ramp("#ffd24a")[3], "#fff4c8"]
    return [dark[1], dark[2], dark[3], dark[4], ramp(dark[4])[4]]


def build(args) -> dict:
    count, fps, loop, colour, low = KINDS[args.kind]
    count, colour = args.frames or count, args.colour or colour
    if not 16 <= args.size <= 128 or not 2 <= count <= 24 or not 1 <= args.zoom <= 16:
        raise InputError("--size 16-128, --frames 2-24, --zoom 1-16")
    if not HEX.fullmatch(colour):
        raise InputError("--colour must be #rrggbb")
    name = args.name or args.kind
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise InputError("the name uses only letters, digits, _ and -")
    allowed = read_allowed(args.palette)
    tones = [rgba(nearest(s, allowed) if allowed else s) for s in shades(args.kind, colour.lower())]
    style = sprite_styles.FAMILIES.get(args.style, args.style)
    if style not in sprite_styles.STYLES:
        raise InputError(f"--style must be one of {', '.join(sprite_styles.STYLES)}")
    smooth, scale = style in sprite_styles.SMOOTH, 1
    if smooth:
        scale = args.scale or 4
        if not 2 <= scale <= 8 or args.size * scale > 512:
            raise InputError("--scale must be 2 to 8, with --size times --scale at most 512")
    elif args.scale:
        raise InputError("--scale is for the smooth styles")
    pixels = {}
    for i in range(count):
        canvas = Canvas(args.size, scale * 2 if smooth else 1)
        draw(args.kind, canvas, i / count if loop else i / (count - 1) * 0.94, args.seed)
        if smooth:
            pixels[f"{name}_{i}"] = sprite_styles.effect(canvas.heat, [t[:3] for t in tones], style,
                                                         scale)
        else:
            pixels[f"{name}_{i}"] = [[tones[min(4, int(h * 5))] if h > 0.04 else (0, 0, 0, 0)
                                      for h in row] for row in canvas.heat]
    if style in sprite_styles.CONSOLE:
        shown = style_console.console({n: [["#" + bytes(p[:3]).hex() if p[3] else None for p in row]
                                           for row in rows] for n, rows in pixels.items()}, style)
        pixels = {n: [[rgba(c) for c in row] for row in rows] for n, rows in shown.items()}
    clips = {name: {"frames": list(pixels), "fps": fps, "loop": loop}}
    side = args.size * scale
    pivot = (side // 2, side - 1 if low else side // 2)
    writes = sheet_files(name, pixels, clips, pivot, Path(args.out), args.preview,
                         1 if smooth else args.zoom, scale)
    return {"name": name, "style": style, "clips": clips, "files": save(writes, args.dry_run),
            "dry_run": args.dry_run}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("kind", choices=[*KINDS, "list"])
    p.add_argument("--out", help="folder for the PNG files")
    p.add_argument("--name")
    p.add_argument("--size", type=int, default=32)
    p.add_argument("--frames", type=int)
    p.add_argument("--colour")
    p.add_argument("--palette")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--style", default="pixel", help=", ".join(sprite_styles.STYLES))
    p.add_argument("--scale", type=int, help="smooth styles: output pixels per sprite pixel "
                                             "(default 4)")
    p.add_argument("--preview", help="also write the sheet enlarged, to look at")
    p.add_argument("--zoom", type=int, default=4)
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.kind == "list":
            data = {"kinds": {k: {"frames": v[0], "fps": v[1], "loop": v[2]}
                              for k, v in KINDS.items()}}
            summary = ", ".join(KINDS)
        else:
            if not args.out:
                raise InputError("give --out")
            data = build(args)
            summary = (f"{'Would write' if args.dry_run else 'Wrote'} "
                       f"{len(data['files'])} file(s).")
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}))
        return 2
    print(json.dumps({"ok": True, "summary": summary, "data": data, "warnings": [],
                      "next": None if args.kind == "list" else "look at the preview"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
