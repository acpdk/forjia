#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=13.0.0,<14"]
# ///
"""Take a generated picture off its flat background, with soft edges and no rim of its colour.

Usage:
  python cut_out.py PICTURE.png --out CUT.png [--key auto|#rrggbb] [--trim] [--preview LOOK.png]

The background is one flat colour, measured on the border. A strong colour (magenta, green, blue)
is removed everywhere, holes included; a white, grey or dark one only where it reaches the border,
so white inside the figure stays. Each edge pixel is a mix of figure and background: the script
works out how much of each and keeps the figure's part. The result has straight alpha.
Prints one JSON line. Exit codes: 0 written, 2 bad input. Needs Pillow.

Method after forge_matte.py of agent-sprite-forge (MIT, Copyright (c) 2026 0x0funky),
https://github.com/0x0funky/agent-sprite-forge, written again for Pillow alone.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
import traceback
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:  # the message comes from main(), as JSON
    Image = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RING = 6            # px of border that must show the background
FLAT = 40           # channel steps from the key that are still background noise on the border
NEAR = 24           # up to here a pixel is background
CLEAR = 60          # from here a pixel can be the figure's own colour
STRONG = 120        # spread between channels of a key that no figure should wear
BAND = 3            # px from the background whose colours may be mixed with it
REACH = 4           # px around an edge pixel where its true colour is looked for
SPILL = 8           # lean to the key left on an edge when the figure has no such colour
OWN = 0.005         # share of the figure that leans to the key: it wears that colour
NO_PILLOW = "Pillow is missing: run the script with `uv run`, or install Pillow 13"
GROUNDS = ((24, 26, 32), (128, 128, 128), (240, 240, 236))


class InputError(ValueError):
    pass


def open_picture(path: str) -> Image.Image:
    try:
        with Image.open(path) as image:
            image.load()
            return image.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InputError(f"cannot read the picture {path}: {exc}") from exc


def parse_key(text: str) -> tuple[int, int, int] | None:
    if text == "auto":
        return None
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        raise InputError("--key must be auto or #rrggbb")
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def measure_key(image: Image.Image, given=None) -> tuple[tuple[int, int, int], float]:
    """The background colour and the share of the border that shows it."""
    width, height = image.size
    if min(width, height) < 4 * RING:
        raise InputError(f"the picture is too small: {width}x{height}")
    border = []
    for box in ((0, 0, width, RING), (0, height - RING, width, height),
                (0, RING, RING, height - RING), (width - RING, RING, width, height - RING)):
        data = image.crop(box).tobytes()
        border += [data[i:i + 4] for i in range(0, len(data), 4)]
    if sum(p[3] < 128 for p in border) > len(border) / 2:
        raise InputError("the background is already transparent; there is nothing to cut")
    key = given or tuple(round(statistics.median(p[c] for p in border)) for c in range(3))
    flat = sum(max(abs(p[c] - key[c]) for c in range(3)) <= FLAT for p in border) / len(border)
    if flat < 0.5:
        raise InputError(f"no flat background: only {flat:.0%} of the border is near "
                         f"#{bytes(key).hex()}; generate the picture again on one flat colour")
    return key, flat


def edge_warnings(key, flat: float) -> list[str]:
    if flat >= 0.98:
        return []
    return [f"{1 - flat:.0%} of the border is not #{bytes(key).hex()}: the figure touches the edge "
            "or the background is not flat; look for a cut limb or a stain"]


def is_strong(key) -> bool:
    return max(key) - min(key) >= STRONG


def lean(colour, key) -> float:
    """How far a colour leans to a strong key: its key channels over the others."""
    middle = (max(key) + min(key)) / 2
    return (min(c for c, k in zip(colour, key) if k > middle)
            - max(c for c, k in zip(colour, key) if k <= middle))


def background_mask(rgb: Image.Image, key, near: int) -> tuple[Image.Image, Image.Image]:
    """The background (255) and every pixel's largest channel distance to the key."""
    r, g, b = ImageChops.difference(rgb, Image.new("RGB", rgb.size, key)).split()
    far = ImageChops.lighter(ImageChops.lighter(r, g), b)
    mask = far.point([255 if v <= near else 0 for v in range(256)])
    if not is_strong(key):  # only what the border reaches
        wide = Image.new("L", (rgb.width + 2, rgb.height + 2), 255)
        wide.paste(mask, (1, 1))
        ImageDraw.floodfill(wide, (0, 0), 128)
        mask = wide.crop((1, 1, rgb.width + 1, rgb.height + 1)).point(
            [255 if v == 128 else 0 for v in range(256)])
    return mask, far


def edge_levels(mask: Image.Image) -> bytearray:
    """0 background, 1 to BAND the rings of pixels next to it, BAND + 1 the inside."""
    levels = bytearray(BAND + 1 - (v > 0) * (BAND + 1) for v in mask.tobytes())
    grown = mask
    for ring in range(1, BAND + 1):
        grown = grown.filter(ImageFilter.MaxFilter(3))
        for i, v in enumerate(grown.tobytes()):
            if v and levels[i] == BAND + 1:
                levels[i] = ring
    return levels


def figure_wears(rgb: Image.Image, levels: bytearray, key) -> float:
    """Share of the inside that leans to a strong key."""
    data = rgb.tobytes()
    inside = [i for i, level in enumerate(levels) if level > BAND]
    if not inside:
        return 0.0
    return sum(lean(data[3 * i:3 * i + 3], key) > 40 for i in inside) / len(inside)


def unmix_edges(rgb: Image.Image, far: Image.Image, levels: bytearray, key, wears: bool):
    """Colour and alpha of every pixel, the edge ones without the background's part."""
    width, height = rgb.size
    colour, distance = bytearray(rgb.tobytes()), far.tobytes()
    source = bytes(colour)
    alpha = bytearray(255 if level else 0 for level in levels)
    disk = [(dx, dy) for dy in range(-REACH, REACH + 1) for dx in range(-REACH, REACH + 1)
            if 0 < dx * dx + dy * dy <= REACH * REACH]
    strong = is_strong(key)
    kr, kg, kb = key
    for ring in range(1, BAND + 1):
        for i in [i for i, level in enumerate(levels) if level == ring]:
            y, x = divmod(i, width)
            r, g, b = source[3 * i] - kr, source[3 * i + 1] - kg, source[3 * i + 2] - kb
            allowed = 8 + 0.5 * math.sqrt(r * r + g * g + b * b)
            total = share = fr = fg = fb = 0.0
            for dx, dy in disk:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < width and 0 <= ny < height):
                    continue
                j = ny * width + nx
                if levels[j] <= ring or distance[j] < CLEAR:
                    continue
                vr, vg, vb = source[3 * j] - kr, source[3 * j + 1] - kg, source[3 * j + 2] - kb
                part = (r * vr + g * vg + b * vb) / (vr * vr + vg * vg + vb * vb)
                if not 0 < part <= 1:
                    continue
                left = (r - part * vr) ** 2 + (g - part * vg) ** 2 + (b - part * vb) ** 2
                if left > allowed * allowed:
                    continue
                weight = math.exp(-part / 0.4)
                total += weight
                share += weight * part
                fr, fg, fb = fr + weight * vr, fg + weight * vg, fb + weight * vb
            if total:
                part = min(1.0, max(0.0, (share / total - 0.04) / 0.92))
                found = (kr + fr / total, kg + fg / total, kb + fb / total)
            else:  # nothing explains it: the figure's own colour, or haze of the background
                part, found = float(distance[i] >= CLEAR), source[3 * i:3 * i + 3]
            if ring > 1:  # alpha never drops on the way in
                around = [alpha[ny * width + nx] for ny in range(max(0, y - 1), min(height, y + 2))
                          for nx in range(max(0, x - 1), min(width, x + 2))
                          if levels[ny * width + nx] == ring - 1]
                part = max(part, max(around, default=0) / 255)
            own = source[3 * i:3 * i + 3]
            # the more of the figure in the pixel, the better its own colour tells
            kept = [(1 - part) * f + part * (k + (c - k) / part) if 0 < part < 1 else c
                    for f, c, k in zip(found, own, key)]
            if strong and not (wears and not total):
                limit = max(SPILL, lean(found, key) + 3) if total else SPILL
                extra = lean(kept, key) - limit
                if extra > 0:
                    middle = (max(key) + min(key)) / 2
                    kept = [c - extra if k > middle else c for c, k in zip(kept, key)]
            colour[3 * i:3 * i + 3] = bytes(min(255, max(0, round(c))) for c in kept)
            alpha[i] = round(255 * part)
    return colour, alpha


def bleed(colour: bytearray, alpha: bytearray, size: tuple[int, int]) -> None:
    """Give the clear pixels next to the figure its colour, so filtering shows no fringe."""
    width, height = size
    painted = bytearray(a > 0 for a in alpha)
    for i, a in enumerate(alpha):
        if not a:
            colour[3 * i:3 * i + 3] = b"\0\0\0"
    for _ in range(2):
        mask = Image.frombytes("L", size, bytes(255 * p for p in painted))
        grown = mask.filter(ImageFilter.MaxFilter(3)).tobytes()
        new = [i for i, v in enumerate(grown) if v and not painted[i]]
        before = bytes(painted)
        for i in new:
            y, x = divmod(i, width)
            near = [ny * width + nx for ny in range(max(0, y - 1), min(height, y + 2))
                    for nx in range(max(0, x - 1), min(width, x + 2)) if before[ny * width + nx]]
            for c in range(3):
                colour[3 * i + c] = round(sum(colour[3 * j + c] for j in near) / len(near))
            painted[i] = 1


def cut(image: Image.Image, given=None) -> tuple[Image.Image, dict, list[str]]:
    key, flat = measure_key(image, given)
    rgb, warnings = image.convert("RGB"), edge_warnings(key, flat)
    mask, far = background_mask(rgb, key, NEAR)
    levels = edge_levels(mask)
    if not any(level > BAND for level in levels):
        raise InputError("nothing is left of the figure; is --key the background colour?")
    wears = figure_wears(rgb, levels, key) if is_strong(key) else 0.0
    colour, alpha = unmix_edges(rgb, far, levels, key, wears > OWN)
    alpha = bytearray(map(min, alpha, image.getchannel("A").tobytes()))
    bleed(colour, alpha, rgb.size)
    out = Image.frombytes("RGB", rgb.size, bytes(colour))
    out.putalpha(Image.frombytes("L", rgb.size, bytes(alpha)))
    name = "#" + bytes(key).hex()
    if wears > OWN:
        warnings.append(f"{wears:.1%} of the figure is close to {name}: parts of it may be gone; "
                        "generate it again on a colour the figure does not wear")
    if not is_strong(key):
        warnings.append(f"{name} is a weak background: gaps closed by the figure stay filled; "
                        "ask for flat magenta, green or blue")
    return out, {"key": name, "width": out.width, "height": out.height,
                 "border_flat": round(flat, 3),
                 "figure_near_key": round(wears, 4),
                 "soft_pixels": sum(0 < a < 255 for a in alpha)}, warnings


def look(picture: Image.Image, zoom: int = 1) -> Image.Image:
    """The result on a dark, a grey and a light ground: a rim shows on one of them."""
    big = picture.resize((picture.width * zoom, picture.height * zoom), Image.Resampling.NEAREST)
    sheet = Image.new("RGB", (big.width * len(GROUNDS), big.height))
    for n, ground in enumerate(GROUNDS):
        sheet.paste(ground, (n * big.width, 0, (n + 1) * big.width, big.height))
        sheet.paste(big, (n * big.width, 0), big)
    return sheet


def save(source: str, files: dict[str, Image.Image], dry_run: bool) -> None:
    for path in files:
        if Path(path).suffix.lower() != ".png":
            raise InputError(f"{path} must end in .png")
        if Path(path).resolve() == Path(source).resolve():
            raise InputError("write to another file: the generated picture is the source")
    for path, image in files.items():
        if not dry_run:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            image.save(path)


def answer(ok: bool, summary: str, data=None, warnings=(), following=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data or {},
                      "warnings": list(warnings), "next": following}))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture")
    parser.add_argument("--out", required=True, help="PNG to write")
    parser.add_argument("--key", default="auto", help="background colour; auto measures the border")
    parser.add_argument("--trim", action="store_true", help="crop to the figure")
    parser.add_argument("--preview", help="PNG with the result on dark, grey and light")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if Image is None:
        return answer(False, NO_PILLOW)
    try:
        out, data, warnings = cut(open_picture(args.picture), parse_key(args.key))
        if args.trim:
            out = out.crop(out.getchannel("A").getbbox())
            data.update(width=out.width, height=out.height)
        files = {args.out: out} | ({args.preview: look(out)} if args.preview else {})
        save(args.picture, files, args.dry_run)
    except (InputError, OSError) as exc:
        return answer(False, str(exc))
    return answer(True, f"{'Would write' if args.dry_run else 'Wrote'} {args.out}.",
                  data | {"files": list(files)}, warnings,
                  "look at the preview: no rim on any ground, nothing of the figure missing")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
