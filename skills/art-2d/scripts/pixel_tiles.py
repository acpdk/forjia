#!/usr/bin/env python3
"""Draw seamless pixel-art terrain and its autotile set from one command.

  python pixel_tiles.py grass --out art/tiles/grass --preview grass-map.png
  python pixel_tiles.py grass --view side --body dirt --set blob --size 16 --out art/tiles/ground
  python pixel_tiles.py water --out art/tiles/water          4 animation frames
  python pixel_tiles.py stone --set fill --variants 4 --out art/tiles/wall

Kinds: grass, dirt, sand, snow, stone, brick, wood, water, lava. Sets:
  blob     47 tiles for "match corners and sides" autotiling (Godot terrains, Tiled mixed sets)
  corners  16 tiles for a dual grid or "match corners" (Tiled corner sets)
  fill     full tiles only, --variants of them
--view top draws ground seen from above, side a platform with its kind on the top edge and --body
inside. Outside the terrain is transparent, so a set lies over any other tile. Writes NAME.png
(water and lava: NAME_0.png to NAME_3.png) and NAME.json, with one entry per tile: its rectangle
and its mask. Blob mask bits say which neighbours are the same terrain: N 1, NE 2, E 4, SE 8,
S 16, SW 32, W 64, NW 128. Corner mask bits: NW 1, NE 2, SW 4, SE 8. --preview draws a random
map with the set, which shows any seam.

Colours: --colour and --body-colour, or --palette (docs/style-bible.md or "#rrggbb,...") to snap
every shade. Prints one JSON object. --dry-run writes nothing. Exit codes: 0 ok, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import random
import re
import sys
from pathlib import Path

import sprite_styles
import style_console
from pixel_sprite import png_bytes, rgba
from sprite_sheet import HEX, InputError, enlarge, nearest, ramp, read_allowed, save

COLOURS = {"grass": "#62a83f", "dirt": "#96663f", "sand": "#dfc07a", "snow": "#e6eef6",
           "stone": "#8b91a0", "brick": "#ad5a48", "wood": "#a8733f", "water": "#3d8fd1",
           "lava": "#ec6a2c"}
MOVING = ("water", "lava")
FRAMES = 4
COLUMNS = 8
N, NE, E, SE, S, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128
AROUND = {N: (0, -1), NE: (1, -1), E: (1, 0), SE: (1, 1), S: (0, 1), SW: (-1, 1), W: (-1, 0),
          NW: (-1, -1)}


# ---------------------------------------------------------------- textures that wrap

class Texture:
    """The shade (0-4) of each pixel of a terrain; every pattern repeats after one tile."""

    def __init__(self, kind: str, size: int, seed: int) -> None:
        self.kind, self.size = kind, size
        rng = random.Random(f"{kind}-{seed}")
        self.grids = {n: [[rng.random() for _ in range(n)] for _ in range(n)] for n in (4, 8)}
        count = 7 if kind == "stone" else 5
        self.points = []
        for _ in range(400):  # spread cells: reject a point too close to another
            p = (rng.random() * size, rng.random() * size, rng.random())
            if all(self.apart(p, q) > size * 0.27 for q in self.points):
                self.points.append(p)
            if len(self.points) == count:
                break

    def apart(self, a, b) -> float:
        dx, dy = (abs(a[i] - b[i]) for i in (0, 1))
        return math.hypot(min(dx, self.size - dx), min(dy, self.size - dy))

    def noise(self, x: float, y: float, cells: int) -> float:
        grid = self.grids[cells]
        u, v = x / self.size * cells, y / self.size * cells
        i, j = math.floor(u), math.floor(v)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)

        def at(p, q):
            return grid[q % cells][p % cells]
        return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) \
            + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b

    def shade(self, x: float, y: float, frame: int) -> int:
        size, kind = self.size, self.kind
        rough = self.noise(x, y, 4) * 0.65 + self.noise(x, y, 8) * 0.35
        if kind in ("grass", "snow"):
            low, high = (0.27, 0.86) if kind == "grass" else (0.12, 0.7)
            return 2 if rough < low else 4 if rough > high and int(x + y) % 2 else 3
        if kind == "dirt":
            return 2 if rough < 0.3 else 4 if rough > 0.84 else 3
        if kind == "sand":
            bend = math.sin(2 * math.pi * (y / size * 3 + 0.35 * math.sin(2 * math.pi * x / size)))
            return 2 if bend < -0.86 else 4 if bend > 0.93 else 3
        if kind == "stone":
            near = sorted((self.apart((x, y), p), p[2], p[1]) for p in self.points)
            gap = near[1][0] - near[0][0]
            if gap < 1.1:
                return 1
            lit = ((near[0][2] - y + size / 2) % size) - size / 2  # above the cell's centre
            return 4 if gap < 2.6 and lit > 1.5 else 2 if near[0][1] < 0.35 or lit < -2.5 else 3
        if kind == "brick":
            high = max(4, size // 4)
            row = int(y // high)
            wide = size // 2
            along = (x + (row % 2) * wide // 2) % wide
            if y % high >= high - 1 or along >= wide - 1:
                return 1
            tone = self.grids[4][row % 4][int((x + (row % 2) * wide // 2) // wide) % 4]
            return 4 if y % high < 1 else 2 if tone < 0.4 else 3
        if kind == "wood":
            high = max(4, size // 4)
            row = int(y // high)
            joint = int(self.grids[4][row % 4][0] * size)
            if y % high >= high - 1 or int(x) == joint:
                return 1
            grain = self.noise(x * 0.5 if x < size else 0, y * 2.0 % size, 8)
            return 4 if y % high < 1 else 2 if grain < 0.36 else 3
        # water and lava: bright lines where two drifting waves meet, back in place after 4 frames
        turn = 2 * math.pi * frame / FRAMES
        u, v = 2 * math.pi * x / size, 2 * math.pi * y / size
        one = math.sin(u + 1.3 * math.sin(v + turn)) + math.sin(2 * v - 0.8 * math.sin(u - turn))
        if kind == "water":
            return 4 if abs(one) < 0.13 else 2 if one < -0.9 else 3
        return 4 if one > 1.25 else 3 if one > 0.1 else 2 if one > -0.95 else 1


# ---------------------------------------------------------------- edges

def wobble(texture: Texture, along: float, side: int) -> float:
    """How far an edge moves in at a pixel; the same on both sides of a tile border."""
    return texture.noise(along, side * 3.0, 8) * 1.8


def depth(texture: Texture, mask: int, x: float, y: float) -> tuple[float, str | None]:
    """(pixels from the terrain's edge, the side it is on) for a blob mask."""
    size = texture.size
    gaps = {N: y + 0.5, S: size - y - 0.5, W: x + 0.5, E: size - x - 0.5}
    best, side = 1e9, None
    for bit, along, name in ((N, x, "N"), (S, x, "S"), (W, y, "W"), (E, y, "E")):
        if not mask & bit:
            d = gaps[bit] - wobble(texture, along, bit % 7)
            if d < best:
                best, side = d, name
    turn = size * 0.3
    for a, b, both in ((N, E, NE), (S, E, SE), (S, W, SW), (N, W, NW)):
        dx, dy = gaps[b], gaps[a]
        if not mask & a and not mask & b and dx < turn and dy < turn:  # a rounded outer corner
            d = turn - math.hypot(turn - dx, turn - dy)
            if d < best:
                best, side = d, side or "N"
        elif mask & a and mask & b and not mask & both:  # a notch
            d = math.hypot(dx, dy) - 1.6
            if d < best:
                best, side = d, "N" if a == N else "S"
    return best, side


def paint(args, textures, mask: int, frame: int, detail) -> list[list]:
    """One tile as rows of (terrain, shade) or None."""
    top, body = textures
    size = args.size
    rows = []
    for y in range(size):
        row: list = []
        for x in range(size):
            d, side = depth(top, mask, x, y)
            if d < 0:
                row.append(None)
                continue
            shade = detail.get((x, y)) or top.shade(x, y, frame)
            if body:
                row.append(platform(top, body, mask, (x, y), d, side, shade))
                continue
            if d < 1:
                shade = 0
            elif d < 2.2:
                shade = 4 if side == "N" else 1 if side == "S" else 2
            row.append(("top", shade))
        rows.append(row)
    return rows


def paint_smooth(args, textures, mask: int, frame: int, detail) -> list[list[tuple]]:
    """One tile as RGBA rows in a smooth style, drawn at twice the output size and halved."""
    top, body = textures
    fine, painter, rows = args.scale * 2, args.painter, []
    # marks become round dots; near one, the dot's shade wins
    marks = {(int(x), int(y)): shade for (x, y), shade in detail.items()}
    for row in range(args.size * fine):
        y, line = (row + 0.5) / fine - 0.5, []
        for column in range(args.size * fine):
            x = (column + 0.5) / fine - 0.5
            d, side = depth(top, mask, x, y)
            if d < 0:
                line.append((0, 0, 0, 0))
                continue
            spot = (math.floor(x + 0.5), math.floor(y + 0.5))
            near = marks.get(spot)
            shade = near if near is not None and math.hypot(x - spot[0], y - spot[1]) < 0.62 \
                else top.shade(x % args.size, y % args.size, frame)
            name = "top"
            if body:
                name, shade = platform(top, body, mask, (x, y), d, side, shade)
            line.append((*(round(min(255, c)) for c in sprite_styles.ground(
                painter, name, shade, d, side, x, y, args.size, top.noise)), 255))
        rows.append(line)
    return sprite_styles.shrink(rows)


def tile_job(job: tuple) -> list[list]:
    args, textures, kind, mask, frame, detail = job
    if kind == "corners":
        return corner_tile(args, textures, mask, frame, detail)
    return (paint_smooth if args.painter else paint)(args, textures, mask, frame, detail)


def platform(top, body, mask, at, d, side, shade) -> tuple[str, int]:
    """Side view: a cap of the kind on edges open to the sky, the body below it."""
    x, y = at
    cap = top.size * 0.24 + top.noise(x, 0, 8) * top.size * 0.2
    if not mask & N and y < cap:
        if d < 1:
            return "top", 1
        return "top", 4 if y < 2.6 else 1 if y > cap - 1.2 else shade
    if d < 1:
        return "body", 0
    inner = body.shade(x, y, 0)
    if d < 2.4 and side in ("E", "S"):
        return "body", 1
    if not mask & N and y < cap + 1.5:
        return "body", 1  # the cap's shadow
    return "body", inner


def details(kind: str, size: int, seed: int) -> dict[tuple[int, int], int]:
    """Tufts and pebbles away from the border, so variants still meet without a seam."""
    rng, out = random.Random(f"{kind}-detail-{seed}"), {}
    marks = {"grass": [((0, 0), 4), ((1, 1), 2), ((2, 0), 4), ((1, 0), 3)],
             "dirt": [((0, 0), 4), ((1, 0), 4), ((0, 1), 1), ((1, 1), 1)],
             "sand": [((0, 0), 2), ((1, 0), 4)], "snow": [((0, 0), 4), ((1, 1), 2)]}.get(kind, [])
    for _ in range(max(1, size * size // 90) if marks else 0):
        x, y = rng.randrange(2, size - 4), rng.randrange(2, size - 3)
        for (dx, dy), shade in marks:
            out[x + dx, y + dy] = shade
    return out


# ---------------------------------------------------------------- sets

def tidy(mask: int) -> int:
    """A corner only counts when both sides next to it are the same terrain."""
    for corner, a, b in ((NE, N, E), (SE, S, E), (SW, S, W), (NW, N, W)):
        if not (mask & a and mask & b):
            mask &= ~corner
    return mask


BLOB = sorted({tidy(m) for m in range(256)})


def corner_tile(args, textures, corners: int, frame: int, detail) -> list[list]:
    """A dual-grid tile: each quarter comes from the blob tile its corner belongs to."""
    size = args.size * (args.scale or 1)
    half = size // 2
    rows: list[list] = [[(0, 0, 0, 0) if args.painter else None] * size for _ in range(size)]
    have = {(-1, -1): corners & 1, (1, -1): corners & 2, (-1, 1): corners & 4, (1, 1): corners & 8}
    for (cx, cy), present in have.items():
        if not present:
            continue
        mask = 255
        flat, tall = (-cx, cy), (cx, -cy)
        if not have[flat]:
            mask &= ~(E if cx < 0 else W)
        if not have[tall]:
            mask &= ~(S if cy < 0 else N)
        if not have[(-cx, -cy)]:
            mask &= ~{(-1, -1): SE, (1, -1): SW, (-1, 1): NE, (1, 1): NW}[cx, cy]
        tile = tile_job((args, textures, "blob", tidy(mask), frame, detail))
        for y in range(half):
            for x in range(half):
                # the quarter of the cell that faces the middle of this tile
                px, py = x + (half if cx < 0 else 0), y + (half if cy < 0 else 0)
                rows[y + (0 if cy < 0 else half)][x + (0 if cx < 0 else half)] = tile[py][px]
    return rows


def build(args) -> dict:
    if args.size not in range(8, 65) or args.size % 4:
        raise InputError("--size must be a multiple of 4 from 8 to 64")
    if not 1 <= args.variants <= 16:
        raise InputError("--variants must be 1 to 16")
    name = args.name or args.kind
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise InputError("the name uses only letters, digits, _ and -")
    chosen = {"top": args.colour or COLOURS[args.kind],
              "body": args.body_colour or COLOURS[args.body]}
    if not all(HEX.fullmatch(c) for c in chosen.values()):
        raise InputError("colours must be #rrggbb")
    allowed = read_allowed(args.palette)
    style = sprite_styles.FAMILIES.get(args.style, args.style)
    if style not in sprite_styles.STYLES:
        raise InputError(f"--style must be one of {', '.join(sprite_styles.STYLES)}")
    args.painter = None
    if style in sprite_styles.SMOOTH:
        args.scale = args.scale or 4
        if not 2 <= args.scale <= 8 or args.size * args.scale > 256:
            raise InputError("--scale must be 2 to 8, with --size times --scale at most 256")
        args.painter = sprite_styles.Painter(style, {
            k: nearest(v.lower(), allowed) if allowed else v for k, v in chosen.items()}, (0, 1, 0))
    elif args.scale:
        raise InputError("--scale is for the smooth styles")
    size = args.size * (args.scale or 1)
    colours = {}
    for part, value in chosen.items():
        for level, shade in enumerate(ramp(value.lower())):
            colours[part, level] = rgba(nearest(shade, allowed) if allowed else shade)
    colours[None] = (0, 0, 0, 0)
    side = args.view == "side"
    textures = (Texture(args.kind, args.size, args.seed),
                Texture(args.body, args.size, args.seed) if side else None)
    plain: dict = {}
    if args.set == "blob":
        tiles = [("blob", m) for m in BLOB] + [("full", 255)] * (args.variants - 1)
    elif args.set == "corners":
        tiles = [("corners", m) for m in range(16)]
    else:
        tiles = [("full", 255)] * args.variants
    frames = FRAMES if args.kind in MOVING else 1
    out, writes, sheets = Path(args.out), [], []
    lines = -(-len(tiles) // COLUMNS)
    wide = min(COLUMNS, len(tiles)) * size
    jobs = [(args, textures, kind, mask, frame,
             plain if kind != "full" else details(args.kind, args.size, args.seed + i))
            for frame in range(frames) for i, (kind, mask) in enumerate(tiles)]
    if args.painter and (os.cpu_count() or 1) > 1:
        with concurrent.futures.ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
            drawn = iter(list(pool.map(tile_job, jobs, chunksize=4)))
    else:
        drawn = map(tile_job, jobs)
    if style in sprite_styles.CONSOLE:
        shown = style_console.console({i: [["#" + bytes(colours[c][:3]).hex() if c else None
                                            for c in row] for row in rows]
                                       for i, rows in enumerate(drawn)}, style)
        drawn = ([[rgba(c) for c in row] for row in rows] for rows in shown.values())
    elif not args.painter:
        drawn = ([[colours[c] for c in row] for row in rows] for rows in drawn)
    for frame in range(frames):
        sheet = [[(0, 0, 0, 0)] * wide for _ in range(lines * size)]
        for i in range(len(tiles)):
            x0, y0 = i % COLUMNS * size, i // COLUMNS * size
            for y, row in enumerate(next(drawn)):
                sheet[y0 + y][x0:x0 + size] = row
        sheets.append(sheet)
        file = f"{name}_{frame}.png" if frames > 1 else f"{name}.png"
        writes.append((out / file, png_bytes(sheet)))
    info = {"tile": size, "style": style, "set": args.set, "columns": COLUMNS, "view": args.view,
            "images": [w[0].name for w in writes], "fps": 5 if frames > 1 else 0,
            "tiles": [{"index": i, "mask": m, "x": i % COLUMNS * size,
                       "y": i // COLUMNS * size, "variant": k == "full"}
                      for i, (k, m) in enumerate(tiles)]}
    writes.append((out / f"{name}.json", json.dumps(info, indent=1).encode()))
    if args.preview:
        sample = sample_map(args, tiles, sheets[0], size)
        writes.append((Path(args.preview), png_bytes(enlarge(sample,
                                                             1 if args.painter else args.zoom))))
    return {"name": name, "style": style, "tile": size, "tiles": len(tiles), "frames": frames,
            "files": save(writes, args.dry_run),
            "dry_run": args.dry_run}


def sample_map(args, tiles, sheet, size: int) -> list[list[tuple]]:
    """A random map drawn with the set."""
    wide, high = 16, 10
    rng = random.Random(args.seed + 5)
    land = {(x, y): args.set == "fill" or rng.random() < 0.62
            for x in range(-1, wide + 1) for y in range(-1, high + 1)}
    for _ in range(2 if args.set != "fill" else 0):  # smooth the noise into islands
        land = {c: sum(land.get((c[0] + dx, c[1] + dy), False)
                       for dx in (-1, 0, 1) for dy in (-1, 0, 1)) >= 5 for c in land}
    first = {}
    for i, (kind, mask) in enumerate(tiles):
        first.setdefault((kind == "corners", mask), []).append(i)
    rows = [[(0, 0, 0, 0)] * (wide * size) for _ in range(high * size)]
    for x in range(wide):
        for y in range(high):
            if args.set == "corners":
                key = sum(bit for bit, (dx, dy) in ((1, (0, 0)), (2, (1, 0)), (4, (0, 1)),
                                                    (8, (1, 1))) if land.get((x + dx, y + dy)))
            elif not land[x, y]:
                continue
            else:
                key = tidy(sum(bit for bit, (dx, dy) in AROUND.items()
                               if land.get((x + dx, y + dy), True)))
            index = rng.choice(first[args.set == "corners", key])
            x0, y0 = index % COLUMNS * size, index // COLUMNS * size
            for dy in range(size):
                rows[y * size + dy][x * size:(x + 1) * size] = sheet[y0 + dy][x0:x0 + size]
    return rows


# ---------------------------------------------------------------- command line

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("kind", choices=list(COLOURS))
    p.add_argument("--out", required=True, help="folder for the sheet and its JSON")
    p.add_argument("--name")
    p.add_argument("--set", choices=["blob", "corners", "fill"], default="blob")
    p.add_argument("--view", choices=["top", "side"], default="top")
    p.add_argument("--body", choices=list(COLOURS), default="dirt", help="inside, in side view")
    p.add_argument("--size", type=int, default=16)
    p.add_argument("--style", default="pixel", help=", ".join(sprite_styles.STYLES))
    p.add_argument("--scale", type=int, help="smooth styles: output pixels per sprite pixel "
                                             "(default 4)")
    p.add_argument("--variants", type=int, default=4, help="full tiles, to break repetition")
    p.add_argument("--colour")
    p.add_argument("--body-colour")
    p.add_argument("--palette", help="docs/style-bible.md or '#rrggbb,...'")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--preview", help="also write a random map drawn with the set")
    p.add_argument("--zoom", type=int, default=3)
    p.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if not 1 <= args.zoom <= 16:
            raise InputError("--zoom must be 1 to 16")
        data = build(args)
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}))
        return 2
    print(json.dumps({"ok": True, "summary": f"{'Would write' if args.dry_run else 'Wrote'} "
                      f"{data['tiles']} {data['tile']} px tiles.", "data": data, "warnings": [],
                      "next": "look at the preview map, then sprite_check.py --tileset"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
