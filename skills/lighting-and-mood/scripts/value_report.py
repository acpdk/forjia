#!/usr/bin/env python3
"""Measure the value (brightness) structure of a game capture and write a grayscale copy.

Reads an 8-bit, non-interlaced PNG (grayscale, RGB, gray+alpha or RGBA), the format
`forjia engine capture` writes. Reports, using Rec. 709 luma on the stored values:
- clipped highlights: share of pixels at 253 or above;
- crushed shadows: share of pixels at 2 or below;
- mean and median value (0-255) and the 5th/95th percentiles;
- with --focus X,Y,W,H (left, top, width and height as fractions 0-1 of the image, not pixels),
  the region it used in pixels and the mean value of that region against the
  rest, so a capture can show whether light pulls the eye to the goal.

Pass when clipped and crushed shares stay under the limits and, if --min-focus-delta is given,
the focus region differs from the rest by at least that many values. The default limits are
starting points (common practice), not published figures; tune them with the art direction.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import traceback
import zlib
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
CLIP_HIGH, CLIP_LOW = 253, 2


class InputError(Exception):
    pass


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path: Path) -> tuple[int, int, list[int]]:
    """Width, height and one luma value (0-255) per pixel."""
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise InputError(f"{path.name} is not a PNG")
    pos, idat, header = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"IDAT":
            idat += chunk
        elif kind == b"IEND":
            break
        pos += 12 + length
    if header is None:
        raise InputError("PNG has no IHDR chunk")
    width, height, depth, colour, _, _, interlace = header
    if depth != 8 or colour not in CHANNELS or interlace:
        raise InputError("Only 8-bit, non-interlaced grayscale/RGB/RGBA PNGs are supported; "
                         "re-save the capture as 8-bit RGB(A)")
    bpp = CHANNELS[colour]
    raw = zlib.decompress(idat)
    stride = width * bpp
    previous = bytearray(stride)
    luma: list[int] = []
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
                line[i] = (line[i] + _paeth(left, up, corner)) & 0xFF
        previous = line
        for x in range(width):
            px = line[x * bpp:(x + 1) * bpp]
            if bpp <= 2:
                luma.append(px[0])
            else:
                luma.append(round(0.2126 * px[0] + 0.7152 * px[1] + 0.0722 * px[2]))
    return width, height, luma


def write_gray(path: Path, width: int, height: int, luma: list[int]) -> None:
    rows = b"".join(b"\x00" + bytes(luma[y * width:(y + 1) * width]) for y in range(height))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    path.write_bytes(PNG_SIGNATURE + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def percentile(sorted_values: list[int], fraction: float) -> int:
    return sorted_values[min(len(sorted_values) - 1, int(fraction * len(sorted_values)))]


def parse_focus(text: str) -> tuple[float, float, float, float]:
    try:
        x, y, w, h = (float(v) for v in text.split(","))
    except ValueError as exc:
        raise InputError("--focus takes X,Y,W,H as fractions 0-1, e.g. 0.4,0.3,0.2,0.3") from exc
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 - x and 0 < h <= 1 - y):
        raise InputError("--focus must lie inside the image: X,Y,W,H are fractions of it "
                         "between 0 and 1, not pixels")
    return x, y, w, h


def analyse(width: int, height: int, luma: list[int], focus: str | None) -> dict:
    ordered = sorted(luma)
    count = len(luma)
    report = {
        "width": width, "height": height,
        "mean": round(sum(luma) / count, 1),
        "median": percentile(ordered, 0.5),
        "p05": percentile(ordered, 0.05), "p95": percentile(ordered, 0.95),
        "clipped_pct": round(100 * sum(v >= CLIP_HIGH for v in luma) / count, 2),
        "crushed_pct": round(100 * sum(v <= CLIP_LOW for v in luma) / count, 2),
    }
    if focus:
        fx, fy, fw, fh = parse_focus(focus)
        x0, y0 = int(fx * width), int(fy * height)
        x1, y1 = max(x0 + 1, int((fx + fw) * width)), max(y0 + 1, int((fy + fh) * height))
        inside = [luma[y * width + x] for y in range(y0, y1) for x in range(x0, x1)]
        total_inside = sum(inside)
        rest = count - len(inside)
        outside_mean = (sum(luma) - total_inside) / rest if rest else 0.0
        report["focus"] = {"fractions": [fx, fy, fw, fh], "pixels": [x0, y0, x1 - x0, y1 - y0]}
        report["focus_mean"] = round(total_inside / len(inside), 1)
        report["rest_mean"] = round(outside_mean, 1)
        report["focus_delta"] = round(report["focus_mean"] - outside_mean, 1)
    return report


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            if key != "problems":
                print(f"  {key}: {value}")
        for line in data.get("problems", []):
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Value (brightness) report for a capture PNG.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("png", help="8-bit PNG capture")
    parser.add_argument("--out", help="write a grayscale copy here (the squint test image)")
    parser.add_argument("--focus", help="X,Y,W,H of the region the eye should go to: left, top, "
                        "width and height as fractions 0-1 of the image, not pixels")
    parser.add_argument("--min-focus-delta", type=float,
                        help="minimum |focus mean - rest mean| in values (0-255)")
    parser.add_argument("--max-clipped", type=float, default=2.0,
                        help="max %% of pixels at 253+ (default 2, common practice)")
    parser.add_argument("--max-crushed", type=float, default=5.0,
                        help="max %% of pixels at 2 or below (default 5, common practice)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.min_focus_delta is not None and not args.focus:
            raise InputError("--min-focus-delta needs --focus")
        width, height, luma = read_png(Path(args.png))
        report = analyse(width, height, luma, args.focus)
    except (InputError, zlib.error, struct.error) as exc:
        return emit(args.json, False, str(exc), {}, 2)
    problems = []
    if report["clipped_pct"] > args.max_clipped:
        problems.append(f"{report['clipped_pct']}% of pixels are blown out (max "
                        f"{args.max_clipped}%)")
    if report["crushed_pct"] > args.max_crushed:
        problems.append(f"{report['crushed_pct']}% of pixels are crushed to black (max "
                        f"{args.max_crushed}%)")
    if args.min_focus_delta is not None and abs(report["focus_delta"]) < args.min_focus_delta:
        problems.append(f"focus region differs from the rest by {abs(report['focus_delta'])} "
                        f"values (min {args.min_focus_delta}); light does not lead the eye")
    if args.out:
        write_gray(Path(args.out), width, height, luma)
        report["gray"] = str(Path(args.out))
    ok = not problems
    summary = ("Value structure within limits." if ok
               else f"{len(problems)} value problem(s).")
    return emit(args.json, ok, summary, {**report, "problems": problems}, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
