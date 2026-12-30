#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=13.0.0,<14"]
# ///
"""Put the leaves of a scan in the cells of one picture, for the trees of grow_tree.py.

Usage:
  python leaf_sheet.py SCAN.png --out leaves.png [--opacity SCAN_Opacity.png] [--turn DEGREES]
                       [--pick 1,3,4] [--cell 256] [--tint 0.6,0.65,0.5] [--dry-run]
  python leaf_sheet.py --needles 0.2 --out needles.png [--cell 256] [--tint 1,1,0.8]

SCAN is a picture with several separate leaves (or sprigs of needles) and its transparency, in
the picture itself or in --opacity, as Poly Haven and ambientCG publish them. Each leaf goes to
its own cell with the stem down: --turn turns the scan first (counterclockwise) when its stems
point elsewhere. Leaves count from 1, left to right and top to bottom; --pick keeps some.
--tint multiplies the colour, for a scan that is too light for the game.
--needles draws sprigs of a conifer, with no scan: the number is the length of a needle against
its sprig, 0.12 for a spruce, 0.2 for a fir, 0.4 for a pine.
Writes the PNG and, next to it, a JSON with the cells, that "sheet" of a species names.
Prints one JSON line. Exit codes: 0 written, 2 bad input. Needs Pillow.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import traceback
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat
except ImportError:  # the message comes from main(), as JSON
    Image = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LOOK = 1024         # px of the longest side of the picture where leaves are told apart
SEEN = 100          # alpha from which a pixel is leaf when telling them apart
SOLID = 140         # alpha under which the colour of a pixel is not the leaf's own
SMALLEST = 0.002    # share of the scan under which a piece is dirt
MARGIN = 3          # px free around each leaf, so that cells do not mix
MOST = 36           # leaves in a sheet
NEEDLE = (58, 78, 42)
TWIG = (88, 64, 40)
SPRIGS = 4          # different sprigs in a sheet of needles
NEEDLES = 110       # needles on each
FINE = 4            # it is drawn this many times larger, for soft edges
NO_PILLOW = "Pillow is missing: run the script with `uv run`, or install Pillow 13"


class InputError(ValueError):
    pass


def open_picture(path: str) -> Image.Image:
    try:
        with Image.open(path) as image:
            image.load()
            return image.copy()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InputError(f"cannot read the picture {path}: {exc}") from exc


def read_scan(path: str, opacity: str | None, turn: float) -> tuple[Image.Image, Image.Image]:
    """Colour and transparency of the scan, turned."""
    image = open_picture(path)
    if opacity:
        alpha = open_picture(opacity).convert("L")
        if alpha.size != image.size:
            raise InputError(f"the opacity is {alpha.size} and the scan {image.size}")
    elif "A" in image.getbands() or "transparency" in image.info:
        alpha = image.convert("RGBA").getchannel("A")
    else:
        raise InputError(f"{path} has no transparency: give it with --opacity")
    if alpha.getextrema()[0] > SEEN:
        raise InputError("nothing in the scan is transparent, so leaves cannot be told apart")
    turned = [part.rotate(turn, Image.Resampling.BICUBIC, expand=True) if turn else part
              for part in (image.convert("RGB"), alpha)]
    return turned[0], turned[1]


def pieces(alpha: Image.Image) -> list[Image.Image]:
    """The mask of each separate leaf, in reading order, at the size of `alpha`."""
    small = alpha.copy()
    small.thumbnail((LOOK, LOOK))
    wide, tall = small.width + 2, small.height + 2   # a clear edge, so no bounds to check
    field = Image.new("L", (wide, tall), 0)
    field.paste(small, (1, 1))
    left = bytearray(v > SEEN for v in field.tobytes())
    found = []
    for start in range(len(left)):
        if not left[start]:
            continue
        left[start], piece = 0, [start]
        for i in piece:   # it grows while it is read
            for j in (i - 1, i + 1, i - wide, i + wide):
                if left[j]:
                    left[j] = 0
                    piece.append(j)
        if len(piece) >= SMALLEST * small.width * small.height:
            found.append(piece)
    masks = []
    for piece in reading_order(found, wide):
        mask = bytearray(wide * tall)
        for i in piece:
            mask[i] = 255
        image = Image.frombytes("L", (wide, tall), bytes(mask)).filter(ImageFilter.MaxFilter(3))
        image = image.crop((1, 1, wide - 1, tall - 1))
        masks.append(image.resize(alpha.size, Image.Resampling.NEAREST))
    return masks


def reading_order(found: list, wide: int) -> list:
    """Rows from top to bottom: a leaf is in the row of the first one whose middle it reaches."""
    boxes = sorted(((min(p) // wide, max(p) // wide, min(i % wide for i in p), n)
                    for n, p in enumerate(found)))
    order = []
    while boxes:
        middle = (boxes[0][0] + boxes[0][1]) / 2
        row = [box for box in boxes if box[0] <= middle]
        boxes = [box for box in boxes if box[0] > middle]
        order += [box[3] for box in sorted(row, key=lambda box: box[2])]
    return [found[n] for n in order]


def parse_pick(text: str | None, count: int) -> list[int]:
    if not text:
        return list(range(min(count, MOST)))
    try:
        chosen = [int(part) - 1 for part in text.split(",")]
    except ValueError as exc:
        raise InputError("--pick must be numbers with commas, such as 1,3,4") from exc
    if len(chosen) > MOST or any(not 0 <= n < count for n in chosen):
        raise InputError(f"--pick takes up to {MOST} numbers from 1 to {count}")
    return chosen


def parse_tint(text: str) -> list[float]:
    try:
        tint = [float(part) for part in text.split(",")]
    except ValueError:
        tint = []
    if len(tint) != 3 or not all(0 <= part <= 4 for part in tint):
        raise InputError("--tint must be three numbers from 0 to 4, such as 0.6,0.65,0.5")
    return tint


def leaf_in_cell(colour, alpha, mask, cell: int) -> tuple[Image.Image, float]:
    """One cell with its leaf standing on the lower edge, and its width against its height."""
    own = ImageChops.multiply(alpha, mask)
    box = own.point([255 if v > 8 else 0 for v in range(256)]).getbbox()
    colour, own = colour.crop(box), own.crop(box)
    solid = own.point([255 if v >= SOLID else 0 for v in range(256)])
    # What is clear, or half clear, takes the colour of the leaf: no light rim around it.
    mean = tuple(round(v) for v in ImageStat.Stat(colour, solid).mean)
    colour = Image.composite(colour, Image.new("RGB", colour.size, mean), solid)
    scale = (cell - 2 * MARGIN) / max(colour.size)
    size = tuple(max(1, int(side * scale)) for side in colour.size)
    out = Image.new("RGBA", (cell, cell), (*mean, 0))
    colour = colour.resize(size, Image.Resampling.LANCZOS)
    colour.putalpha(own.resize(size, Image.Resampling.LANCZOS))
    out.paste(colour, ((cell - size[0]) // 2, cell - MARGIN - size[1]))
    return out, round(min(1.0, size[0] / size[1] + 0.02), 3)


def sheet(scan: tuple, chosen: str | None, cell: int, tint: list[float]):
    colour, alpha = scan
    masks = pieces(alpha)
    if not masks:
        raise InputError("no leaf found: is the transparency the right picture?")
    picks = parse_pick(chosen, len(masks))
    grid = math.ceil(math.sqrt(len(picks)))
    out, widths = Image.new("RGBA", (grid * cell, grid * cell)), []
    for n, pick in enumerate(picks):
        image, wide = leaf_in_cell(colour, alpha, masks[pick], cell)
        row, column = divmod(n, grid)
        out.paste(image, (column * cell, row * cell))
        widths.append(wide)
    return tinted(out, tint), {"cells": len(picks), "grid": grid, "widths": widths}, len(masks)


def sprig(cell: int, long: float, rng) -> Image.Image:
    """A twig that stands on the lower edge, with needles that close towards its tip."""
    side = cell * FINE
    middle, foot, top = side / 2, side * 0.985, side * (0.03 + 0.7 * long)
    out = Image.new("RGBA", (side, side), (*NEEDLE, 0))
    draw, thick = ImageDraw.Draw(out), side / 160
    draw.line([(middle, foot), (middle, top)], fill=(*TWIG, 255), width=max(1, round(thick * 1.6)))
    needles = []
    for n in range(NEEDLES):
        along = n / NEEDLES
        y = foot - (foot - top) * along
        lean = math.radians(48) * (1 - 0.75 * along) * rng.uniform(0.6, 1.15) * (n % 2 * 2 - 1)
        length = long * side * rng.uniform(0.75, 1) * (1 - 0.25 * along)
        bend = rng.uniform(-0.25, 0.25)
        line = [(middle + math.sin(lean + bend * t) * length * t,
                 y - math.cos(lean + bend * t) * length * t) for t in (0, 0.35, 0.7, 1)]
        needles.append((rng.uniform(0.6, 1.25), line))
    for light, line in sorted(needles):   # the dark ones behind
        colour = tuple(min(255, round(part * light)) for part in NEEDLE)
        draw.line(line, fill=(*colour, 255), width=max(1, round(thick)), joint="curve")
    return out.resize((cell, cell), Image.Resampling.LANCZOS)


def needle_sheet(long: float, cell: int, tint: list[float]):
    if not 0.05 <= long <= 0.6:
        raise InputError("--needles must be from 0.05 to 0.6")
    rng, grid = random.Random(3), math.isqrt(SPRIGS)
    out, widths = Image.new("RGBA", (grid * cell, grid * cell)), []
    for n in range(SPRIGS):
        image = sprig(cell, long, rng)
        left, _, right, _ = image.getchannel("A").getbbox()
        widths.append(round(min(1.0, 2 * max(cell / 2 - left, right - cell / 2) / cell + 0.02), 3))
        row, column = divmod(n, grid)
        out.paste(image, (column * cell, row * cell))
    return tinted(out, tint), {"cells": SPRIGS, "grid": grid, "widths": widths}, SPRIGS


def tinted(image: Image.Image, tint: list[float]) -> Image.Image:
    bands = [band.point([min(255, round(v * k)) for v in range(256)])
             for band, k in zip(image.split()[:3], tint, strict=True)]
    return Image.merge("RGBA", (*bands, image.getchannel("A")))


def answer(ok: bool, summary: str, data=None, warnings=(), following=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data or {},
                      "warnings": list(warnings), "next": following}))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scan", nargs="?", help="picture with separate leaves")
    parser.add_argument("--out", required=True, help="PNG to write; the JSON goes next to it")
    parser.add_argument("--opacity", help="transparency of the scan, when it is another picture")
    parser.add_argument("--turn", type=float, default=0.0, help="degrees, counterclockwise")
    parser.add_argument("--needles", type=float, help="draw sprigs: a needle is 0.05 to 0.6 of one")
    parser.add_argument("--pick", help="leaves to keep, such as 1,3,4")
    parser.add_argument("--cell", type=int, default=256, help="px of each cell, 32 to 1024")
    parser.add_argument("--tint", default="1,1,1")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if Image is None:
        return answer(False, NO_PILLOW)
    out = Path(args.out)
    try:
        if out.suffix.lower() != ".png":
            raise InputError("--out must end in .png")
        if (args.scan is None) == (args.needles is None):
            raise InputError("give a scan or --needles, one of the two")
        if out.resolve() in [Path(p).resolve() for p in (args.scan, args.opacity) if p]:
            raise InputError("write to another file: the scan is the source")
        if not 32 <= args.cell <= 1024:
            raise InputError("--cell must be from 32 to 1024")
        tint = parse_tint(args.tint)
        if args.scan:
            scan = read_scan(args.scan, args.opacity, args.turn)
            image, cells, found = sheet(scan, args.pick, args.cell, tint)
        else:
            image, cells, found = needle_sheet(args.needles, args.cell, tint)
        if not args.dry_run:
            out.parent.mkdir(parents=True, exist_ok=True)
            image.save(out)
            text = json.dumps({"picture": out.name, **cells}, indent=2) + "\n"
            out.with_suffix(".json").write_text(text, encoding="utf-8")
    except (InputError, OSError) as exc:
        return answer(False, str(exc))
    warnings = [f"only the first {MOST} of {found} leaves are kept"] * (
        found > MOST and not args.pick)
    return answer(True, f"{'Would write' if args.dry_run else 'Wrote'} {out} with "
                        f"{cells['cells']} of {found} leaves.",
                  {"files": [str(out), str(out.with_suffix(".json"))], "found": found, **cells},
                  warnings, "look at the picture: stems point down, one leaf in each cell")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
