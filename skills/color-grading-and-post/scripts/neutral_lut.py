#!/usr/bin/env python3
"""Write an identity (neutral) colour lookup table to grade in any image editor.

The usual grading loop: capture a frame, paste the neutral LUT strip into a corner of it, grade
the whole image in an image editor, crop the strip back out and load it as the game's LUT. A
neutral LUT changes nothing, so any change in the cropped strip is exactly the grade.

Layouts:
  strip (default): SIZE tiles of SIZE x SIZE side by side, an image SIZE*SIZE wide and SIZE
          high. Red rises left to right inside a tile, green rises top to bottom, blue rises
          from tile to tile. Size 16 gives the 256 x 16 texture Unreal's colour lookup tables
          use; size 32 gives 1024 x 32.
  cube:   an Adobe/Resolve .cube text file (LUT_3D_SIZE N, red changes fastest), which Unity
          HDRP imports as a 3D texture and most grading tools read.

Usage:
  python neutral_lut.py OUT.png [--size 16|32|64]
  python neutral_lut.py OUT.cube --size 33
  python neutral_lut.py --verify GRADED.png  (reports the mean shift of a graded strip)

Exit codes: 0 done, 1 verify found the strip unchanged or not a LUT strip, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import traceback
import zlib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {2: 3, 6: 4}


class InputError(Exception):
    pass


def level(i: int, size: int) -> int:
    return round(i * 255 / (size - 1))


def strip_pixels(size: int) -> list[tuple[int, int, int]]:
    pixels = []
    for g in range(size):
        for b in range(size):
            for r in range(size):
                pixels.append((level(r, size), level(g, size), level(b, size)))
    return pixels


def write_png(path: Path, width: int, height: int, pixels: list[tuple[int, int, int]]) -> None:
    rows = b"".join(b"\x00" + bytes(c for px in pixels[y * width:(y + 1) * width] for c in px)
                    for y in range(height))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(PNG_SIGNATURE + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def write_cube(path: Path, size: int) -> None:
    lines = ['TITLE "neutral"', f"LUT_3D_SIZE {size}"]
    for b in range(size):
        for g in range(size):
            for r in range(size):
                lines.append(f"{r / (size - 1):.6f} {g / (size - 1):.6f} {b / (size - 1):.6f}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def read_rgb(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise InputError(f"{path.name} is not a PNG")
    pos, idat, header = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", data[pos + 8:pos + 8 + length])
        elif kind == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    if header is None:
        raise InputError("PNG has no IHDR chunk")
    width, height, depth, colour, _, _, interlace = header
    if depth != 8 or colour not in CHANNELS or interlace:
        raise InputError("verify needs an 8-bit, non-interlaced RGB or RGBA PNG")
    bpp = CHANNELS[colour]
    raw = zlib.decompress(idat)
    stride = width * bpp
    previous = bytearray(stride)
    pixels = []
    for row in range(height):
        start = row * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1:start + 1 + stride])
        for i in range(stride):
            left = line[i - bpp] if i >= bpp else 0
            up = previous[i]
            corner = previous[i - bpp] if i >= bpp else 0
            if kind == 1:
                line[i] = (line[i] + left) & 0xFF
            elif kind == 2:
                line[i] = (line[i] + up) & 0xFF
            elif kind == 3:
                line[i] = (line[i] + (left + up) // 2) & 0xFF
            elif kind == 4:
                p = left + up - corner
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                pred = left if pa <= pb and pa <= pc else (up if pb <= pc else corner)
                line[i] = (line[i] + pred) & 0xFF
        previous = line
        pixels += [tuple(line[x * bpp:x * bpp + 3]) for x in range(width)]
    return width, height, pixels


def verify(path: Path) -> tuple[bool, str, dict]:
    width, height, pixels = read_rgb(path)
    if width != height * height:
        return False, f"{width}x{height} is not a LUT strip (width must be height squared)", {}
    neutral = strip_pixels(height)
    shift = [0.0, 0.0, 0.0]
    for got, ref in zip(pixels, neutral):
        for c in range(3):
            shift[c] += got[c] - ref[c]
    n = len(pixels)
    mean = [round(s / n, 2) for s in shift]
    biggest = max(abs(v) for v in mean)
    data = {"size": height, "mean_shift_rgb": mean}
    if biggest < 0.5 and all(g == r for g, r in zip(pixels, neutral)):
        return False, "strip is still neutral: the grade was not applied to it", data
    return True, "Graded strip read.", data


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("OK " if ok else "FAIL ") + summary)
        for key, value in data.items():
            print(f"  {key}: {value}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write or verify a neutral LUT.",
                                     epilog="Exit codes: 0 done, 1 verify failed, 2 bad input.")
    parser.add_argument("out", nargs="?", help="output .png strip or .cube file")
    parser.add_argument("--size", type=int, default=32, help="LUT size per axis (default 32)")
    parser.add_argument("--verify", help="graded strip PNG to read back")
    parser.add_argument("--dry-run", action="store_true", help="report, write nothing")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.verify:
            ok, summary, data = verify(Path(args.verify))
            return emit(args.json, ok, summary, data, 0 if ok else 1)
        if not args.out:
            raise InputError("give an output path, or --verify GRADED.png")
        if not 2 <= args.size <= 128:
            raise InputError("--size must be between 2 and 128")
        out = Path(args.out)
        suffix = out.suffix.lower()
        if suffix not in (".png", ".cube"):
            raise InputError("output must end in .png (strip) or .cube")
        data = {"out": str(out), "size": args.size, "layout": suffix[1:],
                "dimensions": f"{args.size * args.size}x{args.size}" if suffix == ".png"
                else f"{args.size}^3"}
        if not args.dry_run:
            if suffix == ".png":
                write_png(out, args.size * args.size, args.size, strip_pixels(args.size))
            else:
                write_cube(out, args.size)
        data["written"] = not args.dry_run
        return emit(args.json, True, "Neutral LUT ready." if not args.dry_run
                    else "Dry run: nothing written.", data, 0)
    except (InputError, zlib.error, struct.error) as exc:
        return emit(args.json, False, str(exc), {}, 2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
