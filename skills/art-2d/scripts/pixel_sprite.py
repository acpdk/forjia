#!/usr/bin/env python3
"""Draw pixel-art sprites from text grids and a fixed palette, with no editor window.

Usage:
  python pixel_sprite.py SPEC.json --out DIR [--scale N] [--dry-run]

SPEC.json:
  {"palette": {".": null, "k": "#1a1c2c", "r": "#b13e53", ...},   # null is transparent
   "max_colours": 16,                                              # optional palette limit
   "frames": {"hero_idle_0": ["..kk..", ".krrk.", ...], ...},      # one string per row
   "sheet": {"name": "hero", "columns": 4}}                        # optional sprite sheet
Every frame is written to DIR/<frame>.png at --scale (nearest neighbour, so pixels stay square),
and with "sheet" also DIR/<name>.png plus DIR/<name>.json (frame rectangles, the layout the
engine importers read). Checks: rows of equal width, every frame the same size, every character
in the palette, palette within max_colours. Prints one JSON object. Exit codes: 0 ok, 1 a
check failed, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import traceback
import zlib
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_SCALE = 64


def rgba(value: str | None) -> tuple[int, int, int, int]:
    if value is None:
        return (0, 0, 0, 0)
    text = value.lstrip("#")
    if len(text) not in (6, 8) or any(c not in "0123456789abcdefABCDEF" for c in text):
        raise ValueError(f"colour {value!r} is not #rrggbb or #rrggbbaa")
    parts = [int(text[i:i + 2], 16) for i in range(0, len(text), 2)]
    return tuple(parts + [255] * (4 - len(parts)))  # type: ignore[return-value]


def png_bytes(pixels: list[list[tuple[int, int, int, int]]]) -> bytes:
    height, width = len(pixels), len(pixels[0])
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def render(rows: list[str], palette: dict, scale: int) -> list[list[tuple]]:
    out = []
    for row in rows:
        line = [palette[ch] for ch in row for _ in range(scale)]
        out += [line] * scale
    return out


def check(spec: dict) -> tuple[list[str], dict, dict]:
    problems: list[str] = []
    palette_raw = spec.get("palette")
    frames = spec.get("frames")
    if not isinstance(palette_raw, dict) or not palette_raw:
        raise ValueError("palette must be an object of one-character keys")
    if not isinstance(frames, dict) or not frames:
        raise ValueError("frames must be an object of name -> list of rows")
    palette = {}
    for key, value in palette_raw.items():
        if len(key) != 1:
            raise ValueError(f"palette key {key!r} must be one character")
        palette[key] = rgba(value)
    opaque = {c for c in palette.values() if c[3]}
    limit = spec.get("max_colours")
    if limit and len(opaque) > int(limit):
        problems.append(f"palette has {len(opaque)} colours, more than max_colours {limit}")
    sizes = set()
    for name, rows in frames.items():
        if not isinstance(rows, list) or not rows or not all(isinstance(r, str) for r in rows):
            problems.append(f"{name}: rows must be a non-empty list of strings")
            continue
        widths = {len(r) for r in rows}
        if len(widths) != 1:
            problems.append(f"{name}: rows have different widths {sorted(widths)}")
        unknown = sorted({ch for r in rows for ch in r} - set(palette))
        if unknown:
            problems.append(f"{name}: characters not in the palette: {''.join(unknown)}")
        sizes.add((max(widths), len(rows)))
    if len(sizes) > 1:
        problems.append(f"frames have different sizes {sorted(sizes)}; a sheet needs one size")
    return problems, palette, frames


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec")
    parser.add_argument("--out", required=True)
    parser.add_argument("--scale", type=int, default=1)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not 1 <= args.scale <= MAX_SCALE:
            raise ValueError(f"--scale must be 1 to {MAX_SCALE}")
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        problems, palette, frames = check(spec)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "summary": f"bad input: {exc}", "data": {},
                          "warnings": [], "next": None}))
        return 2
    out = Path(args.out)
    written = []
    if not problems:
        names = list(frames)
        width, height = len(frames[names[0]][0]), len(frames[names[0]])
        images = {n: render(frames[n], palette, args.scale) for n in names}
        for name, image in images.items():
            written.append(str(out / f"{name}.png"))
            if not args.dry_run:
                out.mkdir(parents=True, exist_ok=True)
                (out / f"{name}.png").write_bytes(png_bytes(image))
        sheet = spec.get("sheet")
        if sheet:
            columns = max(1, min(int(sheet.get("columns", len(names))), len(names)))
            rows_n = -(-len(names) // columns)
            fw, fh = width * args.scale, height * args.scale
            canvas = [[(0, 0, 0, 0)] * (fw * columns) for _ in range(fh * rows_n)]
            data = {"frames": {}, "meta": {"image": f"{sheet['name']}.png",
                                           "size": {"w": fw * columns, "h": fh * rows_n},
                                           "scale": args.scale}}
            for index, name in enumerate(names):
                x, y = (index % columns) * fw, (index // columns) * fh
                for dy, line in enumerate(images[name]):
                    canvas[y + dy][x:x + fw] = line
                data["frames"][name] = {"frame": {"x": x, "y": y, "w": fw, "h": fh}}
            written += [str(out / f"{sheet['name']}.png"), str(out / f"{sheet['name']}.json")]
            if not args.dry_run:
                out.mkdir(parents=True, exist_ok=True)
                (out / f"{sheet['name']}.png").write_bytes(png_bytes(canvas))
                (out / f"{sheet['name']}.json").write_text(json.dumps(data, indent=2),
                                                           encoding="utf-8")
    ok = not problems
    print(json.dumps({"ok": ok, "summary": (f"{'Would write' if args.dry_run else 'Wrote'} "
                                            f"{len(written)} file(s).") if ok else
                      f"{len(problems)} problem(s) in the sprite spec.",
                      "data": {"files": written, "problems": problems,
                               "dry_run": args.dry_run},
                      "warnings": [], "next": "sprite_check.py on the PNGs" if ok else None}))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
