#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=13.0.0,<14"]
# ///
"""Read a generated "pixel art" picture on its own grid and write the real sprite, one pixel a cell.

Usage:
  python read_pixels.py PICTURE.png --out SPRITE.png [--colours 32] [--palette FILE] [--cell PX]
                        [--key auto|#rrggbb] [--preview LOOK.png]

An image model paints squares of uneven size on no exact grid, so resizing gives mud. The script
finds the size of the squares, follows their lines one by one, and takes one colour from the
middle of each. One figure per picture, on one flat background colour. A whole scene is refused:
its sky or wall would be taken for the background and lost.
Prints one JSON line. Exit codes: 0 written, 1 the grid is doubtful (written, look at it),
2 bad input. Needs Pillow.

Method after forge_pixelgrid.py of agent-sprite-forge (MIT, Copyright (c) 2026 0x0funky),
https://github.com/0x0funky/agent-sprite-forge; the line search is another one.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import statistics
import sys
import traceback

import cut_out
import sprite_sheet
from cut_out import Image, InputError

SMALLEST, LARGEST = 3.0, 80.0   # px of a painted square
NOISE = 10          # a channel step below this is no edge
BACK = 70           # channel steps from the key that are still background in a soft picture
STRETCH = 0.35      # a square may be this much smaller or larger than the others
STIFF = 2.0         # what it costs a line to leave the even spacing
MERGE = 0.02        # OKLab distance under which two colours are one
HUE = 2             # hue counts this much more than light: dark blue and dark brown stay two
SCENE = 0.8         # less of the border than this in one colour: a scene, not a figure on a ground
PURE = 32           # channel steps from a cell's colour that still count as it
DOUBT = 0.75        # below this purity the grid is probably wrong
ON_GRID = 0.25      # or below this: smooth pictures gave 0.07 to 0.11, squares 0.38 up


# ---------------------------------------------------------------- the grid

def edge_profile(rgb: Image.Image, vertical: bool) -> list[float]:
    """How much colour changes at each line: item i is the line before pixel i."""
    if not vertical:
        rgb = rgb.transpose(Image.Transpose.TRANSPOSE)
    width, height = rgb.size
    left, right = rgb.crop((0, 0, width - 1, height)), rgb.crop((1, 0, width, height))
    total = [0.0] * (width - 1)
    for band in cut_out.ImageChops.difference(left, right).split():
        steps = band.point([v if v >= NOISE else 0 for v in range(256)]).convert("F")
        row = steps.resize((width - 1, 1), Image.Resampling.BOX)
        total = [t + row.getpixel((x, 0)) for x, t in enumerate(total)]
    return [0.0, *total]


def strength(profile: list[float], cell: float) -> float:
    """How strongly the edges repeat every `cell` pixels."""
    turn = 2 * math.pi / cell
    mean = sum(profile) / len(profile)
    n = len(profile) - 1
    real = imaginary = 0.0
    for i, value in enumerate(profile):
        weight = (value - mean) * (0.5 - 0.5 * math.cos(2 * math.pi * i / n))
        real += weight * math.cos(turn * i)
        imaginary += weight * math.sin(turn * i)
    return math.hypot(real, imaginary)


def find_cells(across: list[float], down: list[float]) -> tuple[float, float]:
    """The size of the painted squares, looked for in both directions at once: they are square."""
    top = min(LARGEST, min(len(across), len(down)) / 4)
    if top <= SMALLEST or not max(across) or not max(down):
        raise InputError("the figure is too small to hold a grid of squares")
    loud = [sum(p) for p in (across, down)]

    def both(cell: float) -> float:
        return strength(across, cell) / loud[0] + strength(down, cell) / loud[1]

    tries = [SMALLEST]
    while tries[-1] * 1.005 <= top:
        tries.append(tries[-1] * 1.005)
    found = {cell: both(cell) for cell in tries}
    cell = max(found, key=found.get)
    if found[cell] < 2.5 * statistics.median(found.values()):
        raise InputError("no grid of painted squares found: give --cell PX, or use cut_out.py "
                         "for a picture that is not pixel art")
    while 2 * cell <= top:  # half a square repeats as strongly as the square itself
        double = max((2 * cell * (1 + d / 100) for d in range(-4, 5)), key=both)
        if both(double) < 0.6 * both(cell):
            break
        cell = double
    near = [cell * (1 + d / 400) for d in range(-16, 17)]  # each direction may differ a little
    return (max(near, key=lambda c: strength(across, c)),
            max(near, key=lambda c: strength(down, c)))


def grid_lines(profile: list[float], cell: float, low: int, high: int) -> list[int]:
    """The lines from `low` to `high`: on the edges, and as evenly spaced as those allow."""
    start, end = max(0, low - round(cell)), min(len(profile), high + round(cell))
    peaks = sorted(profile[low:high + 1], reverse=True)[:max(3, round((high - low) / cell))]
    full = statistics.median(peaks) or 1.0
    gain = [min(1.0, value / full) for value in profile] + [0.0]
    steps = [(s, STIFF * ((s - cell) / cell) ** 2)
             for s in range(max(2, math.floor(cell * (1 - STRETCH))),
                            math.ceil(cell * (1 + STRETCH)) + 1)]
    best, before = {}, {}
    for at in range(start, end + 1):
        options = [(best[at - s] - cost, at - s) for s, cost in steps if at - s in best]
        if at < start + cell:
            options.append((0.0, -1))
        if options:
            value, before[at] = max(options)
            best[at] = value + gain[at] - 0.35  # a line on no edge costs, so none is added freely
    at = max((a for a in best if a > end - cell), key=best.get)
    lines = []
    while at >= 0:
        lines.append(at)
        at = before[at]
    return lines[::-1]


def on_grid(profile: list[float], lines: list[int]) -> float:
    """How much of the edges lies on the lines: 0 as if by chance, 1 all of it."""
    near = {at + d for at in lines for d in (-1, 0, 1)}
    share = sum(v for i, v in enumerate(profile) if i in near) / (sum(profile) or 1.0)
    chance = min(0.95, len(near) / len(profile))
    return (share - chance) / (1 - chance)


# ---------------------------------------------------------------- the cells

def read_cells(rgb: Image.Image, back: Image.Image, xs: list[int], ys: list[int]):
    """Rows of (r, g, b) or None for background, and the share of clean pixels in the cells."""
    data, empty, width = rgb.tobytes(), back.tobytes(), rgb.width
    rows, clean = [], []
    for top, bottom in itertools.pairwise(ys):
        inset = max(1, round((bottom - top) * 0.2)) if bottom - top > 2 else 0
        row = []
        for left, right in itertools.pairwise(xs):
            side = max(1, round((right - left) * 0.2)) if right - left > 2 else 0
            spots = [y * width + x for y in range(top + inset, bottom - inset)
                     for x in range(left + side, right - side)]
            seen = [data[3 * i:3 * i + 3] for i in spots if not empty[i]]
            if 2 * len(seen) <= len(spots):
                row.append(None)
                continue
            colour = tuple(round(statistics.median(p[c] for p in seen)) for c in range(3))
            clean.append(sum(max(abs(p[c] - colour[c]) for c in range(3)) <= PURE
                             for p in seen) / len(seen))
            row.append(colour)
        rows.append(row)
    return rows, sum(clean) / max(1, len(clean))


def neighbours(rows, x: int, y: int):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        inside = 0 <= y + dy < len(rows) and 0 <= x + dx < len(rows[0])
        yield rows[y + dy][x + dx] if inside else None


def is_tinted(colour, key) -> bool:
    """Mixed with the background: a strong lean, or a dark colour of the very hue of the key."""
    extra = cut_out.lean(colour, key)
    return extra > 40 or extra > max(10, 0.5 * max(colour))


def drop_tint(rows, key) -> int:
    """Edge cells mixed with a strong background take the nearest clean colour beside them."""
    cells = [(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c]
    edge = {(x, y) for x, y in cells if None in neighbours(rows, x, y)}
    inner = [rows[y][x] for x, y in cells if (x, y) not in edge]
    if not inner or sum(cut_out.lean(c, key) > 40 for c in inner) > cut_out.OWN * len(inner):
        return 0  # the figure wears that colour
    tinted = [(x, y) for x, y in cells if is_tinted(rows[y][x], key)]
    changes = {}
    for x, y in tinted:
        own = rows[y][x]
        near = [c for c in neighbours(rows, x, y) if c and not is_tinted(c, key)]
        changes[x, y] = min(near, key=lambda c: abs(sum(c) - sum(own))) if near else None
    for (x, y), colour in changes.items():
        rows[y][x] = colour
    return len(changes)


def drop_specks(rows, smallest: int = 3) -> int:
    """Remove stray groups of up to `smallest` cells; keep them when they are all there is."""
    left = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c}
    groups = []
    while left:
        group, queue = set(), [left.pop()]
        while queue:
            x, y = queue.pop()
            group.add((x, y))
            for near in [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]:
                if near in left:
                    left.remove(near)
                    queue.append(near)
        groups.append(group)
    small = [g for g in groups if len(g) <= smallest]
    if len(small) == len(groups):
        return 0
    for x, y in set().union(*small):
        rows[y][x] = None
    return sum(map(len, small))


# ---------------------------------------------------------------- the colours

def oklab(colour) -> tuple[float, float, float]:
    r, g, b = (c / 3294.6 if c <= 10.31 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in colour)
    one = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    two = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    three = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (0.2104542553 * one + 0.7936177850 * two - 0.0040720468 * three,
            HUE * (1.9779984951 * one - 2.4285922050 * two + 0.4505937099 * three),
            HUE * (0.0259040371 * one + 0.7827717662 * two - 0.8086757660 * three))


def fewer_colours(rows, most: int) -> dict:
    """Which colour each one becomes. The closest pair goes first, so a rare one (an eye) stays."""
    count = {}
    for colour in (c for row in rows for c in row if c):
        count[colour] = count.get(colour, 0) + 1
    groups = []  # [place in OKLab, cells, colour]: the middle of the colours that joined it

    def join(group, place, cells, colour) -> None:
        total = group[1] + cells
        for part, other in ((0, place), (2, colour)):
            group[part] = tuple((a * group[1] + b * cells) / total
                                for a, b in zip(group[part], other))
        group[1] = total

    for colour in sorted(count, key=lambda c: (-count[c], c)):
        place = oklab(colour)
        near = min(groups, key=lambda g: math.dist(g[0], place), default=None)
        if near and math.dist(near[0], place) < MERGE:
            join(near, place, count[colour], colour)
        else:
            groups.append([place, count[colour], colour])
    while len(groups) > most:
        a, b = min(((a, b) for a in range(len(groups)) for b in range(a)),
                   key=lambda p: math.dist(groups[p[0]][0], groups[p[1]][0]))
        join(groups[b], *groups.pop(a))
    palette = [(oklab(kept), kept) for kept in (tuple(map(round, g[2])) for g in groups)]
    return {colour: min(palette, key=lambda p: math.dist(p[0], oklab(colour)))[1]
            for colour in count}


def to_palette(colours, allowed: list[str]) -> dict:
    out = {}
    for colour in colours:
        near = sprite_sheet.nearest("#" + bytes(colour).hex(), allowed)
        out[colour] = tuple(bytes.fromhex(near[1:]))
    return out


# ---------------------------------------------------------------- the command

def figure_on_ground(image: Image.Image, key):
    """The picture, its background mask, the colour behind it (None when it was transparent) and
    the warnings about its border."""
    alpha = image.getchannel("A")
    if key is None and alpha.resize((1, 1)).getpixel((0, 0)) < 250:
        solid = alpha.point([255 if v >= 128 else 0 for v in range(256)])
        rgb = Image.new("RGB", image.size, (255, 0, 255))
        rgb.paste(image, (0, 0), solid)
        return rgb, cut_out.ImageChops.invert(solid), None, []
    given = key
    key, flat = cut_out.measure_key(image, given)
    if given is None and flat < SCENE:
        raise InputError(f"this looks like a whole scene: only {flat:.0%} of the border is "
                         f"#{bytes(key).hex()}, and that part would be lost as background. This "
                         "script reads one figure on a flat colour; if it is one, give --key with "
                         "that colour")
    rgb = image.convert("RGB")
    back, _ = cut_out.background_mask(rgb, key, BACK if cut_out.is_strong(key) else cut_out.NEAR)
    return rgb, back, key, cut_out.edge_warnings(key, flat)


def read(image: Image.Image, key=None, cell: float | None = None, colours: int = 32,
         allowed: list[str] | None = None) -> tuple[Image.Image, dict, list[str]]:
    rgb, back, key, warnings = figure_on_ground(image, key)
    strong = key is not None and cut_out.is_strong(key)
    box = cut_out.ImageChops.invert(back).getbbox()
    if not box:
        raise InputError("nothing is left of the figure; is --key the background colour?")
    margin = 8
    area = (max(0, box[0] - margin), max(0, box[1] - margin),
            min(rgb.width, box[2] + margin), min(rgb.height, box[3] + margin))
    rgb, back = rgb.crop(area), back.crop(area)
    box = tuple(v - area[n % 2] for n, v in enumerate(box))
    across, down = edge_profile(rgb, True), edge_profile(rgb, False)
    cell_x, cell_y = (cell, cell) if cell else find_cells(across, down)
    xs = grid_lines(across, cell_x, box[0], box[2])
    ys = grid_lines(down, cell_y, box[1], box[3])
    aligned = min(on_grid(across, xs), on_grid(down, ys))
    rows, purity = read_cells(rgb, back, xs, ys)
    changed = drop_tint(rows, key) if strong else 0
    specks = drop_specks(rows)
    used = {c for row in rows for c in row if c}
    if not used:
        raise InputError("no cell holds the figure: check --cell and --key")
    final = to_palette(used, allowed) if allowed else fewer_colours(rows, colours)
    out = Image.new("RGBA", (len(xs) - 1, len(ys) - 1), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, colour in enumerate(row):
            if colour:
                out.putpixel((x, y), (*final[colour], 255))
    out = out.crop(out.getchannel("A").getbbox())
    doubtful = purity < DOUBT or aligned < ON_GRID
    if doubtful:
        warnings.append("the grid is probably wrong: count the squares across the figure and give "
                        "--cell, or use cut_out.py when the picture is not pixel art")
    if key and not strong:
        warnings.append("a weak background colour leaves closed gaps filled and light edges cut; "
                        "ask for flat magenta, green or blue")
    return out, {"key": "#" + bytes(key).hex() if key else "transparent",
                 "width": out.width, "height": out.height,
                 "cell": [round(cell_x, 2), round(cell_y, 2)], "purity": round(purity, 3),
                 "on_grid": round(aligned, 3), "doubtful": doubtful,
                 "colours": len(set(final.values())), "tinted_cells": changed,
                 "specks": specks}, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture")
    parser.add_argument("--out", required=True, help="PNG to write, at its real size")
    parser.add_argument("--key", default="auto", help="background colour; auto measures the border")
    parser.add_argument("--cell", type=float, help="px of a painted square, when auto fails")
    parser.add_argument("--colours", type=int, default=32, help="most colours to keep")
    parser.add_argument("--palette", help="#rrggbb list or a file: use only these colours")
    parser.add_argument("--preview", help="PNG with the sprite enlarged on dark, grey and light")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if Image is None:
        return cut_out.answer(False, cut_out.NO_PILLOW)
    try:
        if args.cell is not None and not SMALLEST <= args.cell <= LARGEST:
            raise InputError(f"--cell must be {SMALLEST:g} to {LARGEST:g}")
        if not 2 <= args.colours <= 256:
            raise InputError("--colours must be 2 to 256")
        out, data, warnings = read(cut_out.open_picture(args.picture), cut_out.parse_key(args.key),
                                   args.cell, args.colours, sprite_sheet.read_allowed(args.palette))
        files = {args.out: out}
        if args.preview:
            files[args.preview] = cut_out.look(out, max(1, 512 // max(out.size)))
        cut_out.save(args.picture, files, args.dry_run)
    except (InputError, sprite_sheet.InputError, OSError) as exc:
        return cut_out.answer(False, str(exc))
    cut_out.answer(not data["doubtful"],
                   f"{'Would write' if args.dry_run else 'Wrote'} {args.out}, "
                   f"{out.width}x{out.height}.", data | {"files": list(files)}, warnings,
                   "compare the preview with the picture: eyes, outline and thin parts")
    return int(data["doubtful"])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
