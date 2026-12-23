#!/usr/bin/env python3
"""Write or check a toon light ramp: a 1-pixel-high strip that maps N·L (0 left, 1 right) to
a light level in hard bands.

Write:  toon_ramp.py ramp.png --bands 3 [--width 256] [--shadow 0.45] [--soft 0]
Check:  toon_ramp.py --check ramp.png [--min-bands 2] [--max-bands 4]

The check reads the first row of an 8-bit PNG (grey, RGB or RGBA, no interlace) and counts
bands: runs of equal value separated by a jump. It fails when:
- the band count is outside the allowed range (2-3 is the common toon look; 4 starts to read
  as smooth shading, common practice);
- a transition is soft: more than `--max-soft` pixels of in-between values (a soft edge with
  linear filtering turns hard bands into a gradient);
- the ramp gets darker from left to right (N·L = 1 must be the lit end);
- the darkest band is pure black (shadows filled with black lose the form and the colour;
  toon shadows are a tint, common practice).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import struct
import sys
import traceback
import zlib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}  # PNG colour type -> channels


class InputError(Exception):
    pass


def ramp_values(bands: int, width: int, shadow: float, soft: int) -> list[int]:
    """Band levels spread from `shadow` to 1.0; `soft` pixels of blend at each step."""
    if bands < 2:
        raise InputError("--bands must be 2 or more")
    if not 0 < shadow < 1:
        raise InputError("--shadow must be between 0 and 1 (exclusive)")
    if width < bands * (soft + 2):
        raise InputError("--width is too small for that many bands")
    levels = [shadow + (1 - shadow) * i / (bands - 1) for i in range(bands)]
    values = []
    for x in range(width):
        t = x / (width - 1) * bands
        band = min(int(t), bands - 1)
        value = levels[band]
        edge = band * width / bands
        if soft and band > 0 and x - edge < soft:  # blend from the band below
            mix = (x - edge + 1) / (soft + 1)
            value = levels[band - 1] + (value - levels[band - 1]) * mix
        values.append(round(value * 255))
    return values


def write_png(path: Path, values: list[int]) -> None:
    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", len(values), 1, 8, 0, 0, 0, 0)
    raw = b"\x00" + bytes(values)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _unfilter(kind: int, line: bytearray, prev: bytes, bpp: int) -> bytearray:
    for i in range(len(line)):
        a = line[i - bpp] if i >= bpp else 0
        b = prev[i]
        c = prev[i - bpp] if i >= bpp else 0
        if kind == 1:
            line[i] = (line[i] + a) & 255
        elif kind == 2:
            line[i] = (line[i] + b) & 255
        elif kind == 3:
            line[i] = (line[i] + (a + b) // 2) & 255
        elif kind == 4:
            p = a + b - c
            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
            line[i] = (line[i] + pred) & 255
    return line


def read_first_row(path: Path) -> list[int]:
    """Luma of each pixel in the first row of an 8-bit PNG."""
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise InputError(f"{path.name} is not a PNG")
    pos, idat, width, colour = 8, b"", 0, 0
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            width, _, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if depth != 8 or colour not in CHANNELS or interlace:
                raise InputError("ramp must be an 8-bit grey, RGB or RGBA PNG, not interlaced")
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    channels = CHANNELS[colour]
    raw = zlib.decompress(idat)
    stride = width * channels
    row = _unfilter(raw[0], bytearray(raw[1:1 + stride]), bytes(stride), channels)
    if channels <= 2:
        return [row[x * channels] for x in range(width)]
    return [round(0.2126 * row[x * channels] + 0.7152 * row[x * channels + 1]
                  + 0.0722 * row[x * channels + 2]) for x in range(width)]


def measure(values: list[int], tolerance: int = 2) -> dict:
    """Bands are runs of near-equal values at least 2 px long; anything between is blend."""
    runs: list[list[int]] = []  # [value, length]
    for v in values:
        if runs and abs(runs[-1][0] - v) <= tolerance:
            runs[-1][1] += 1
        else:
            runs.append([v, 1])
    bands = [r for r in runs if r[1] >= 2]
    soft = 0
    worst_soft = 0
    for r in runs:
        if r[1] >= 2:
            worst_soft = max(worst_soft, soft)
            soft = 0
        else:
            soft += 1
    return {"width": len(values), "bands": len(bands), "levels": [r[0] for r in bands],
            "widest_blend_px": max(worst_soft, soft)}


def check(values: list[int], min_bands: int, max_bands: int, max_soft: int) -> tuple[dict,
                                                                                     list[str]]:
    found = measure(values)
    problems = []
    if not min_bands <= found["bands"] <= max_bands:
        problems.append(f"{found['bands']} bands; a toon ramp needs {min_bands}-{max_bands}")
    if found["widest_blend_px"] > max_soft:
        problems.append(f"a band edge blends over {found['widest_blend_px']} px (max "
                        f"{max_soft}); author hard steps and sample with nearest filtering")
    levels = found["levels"]
    if any(b < a for a, b in itertools.pairwise(levels)):
        problems.append("the ramp gets darker towards N·L = 1; the right end must be the lit end")
    if levels and levels[0] == 0:
        problems.append("the shadow band is pure black; use a tint (about 0.3-0.6) so the "
                        "colour and form survive")
    return found, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write or check a toon light ramp PNG.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("png", help="ramp PNG to write, or to read with --check")
    parser.add_argument("--check", action="store_true", help="check an existing ramp")
    parser.add_argument("--bands", type=int, default=3)
    parser.add_argument("--width", type=int, default=256)
    parser.add_argument("--shadow", type=float, default=0.45, help="darkest level, 0-1")
    parser.add_argument("--soft", type=int, default=0, help="blend pixels at each step")
    parser.add_argument("--min-bands", type=int, default=2)
    parser.add_argument("--max-bands", type=int, default=3)
    parser.add_argument("--max-soft", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true", help="report without writing")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    path = Path(args.png)
    try:
        if args.check:
            values = read_first_row(path)
        else:
            values = ramp_values(args.bands, args.width, args.shadow, args.soft)
        found, problems = check(values, args.min_bands, args.max_bands, args.max_soft)
        if not args.check and not args.dry_run:
            write_png(path, values)
    except (InputError, OSError, zlib.error, struct.error, IndexError) as exc:
        ok, code, summary, found, problems = False, 2, str(exc), {}, []
    else:
        ok = not problems
        code = 0 if ok else 1
        verb = "checked" if args.check else ("would write" if args.dry_run else "wrote")
        summary = (f"Ramp {verb}: {found['bands']} bands." if ok
                   else f"{len(problems)} ramp problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary,
                          "data": {"ramp": str(path), **found, "problems": problems},
                          "warnings": [], "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
