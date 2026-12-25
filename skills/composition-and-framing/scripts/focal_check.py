#!/usr/bin/env python3
"""Find where a capture pulls the eye and check it against the intended focal point.

Reads an 8-bit, non-interlaced PNG (grayscale, RGB, gray+alpha or RGBA), the format
`forjia engine capture` writes. It shrinks the image to a coarse grid and scores every cell for
attention with three cues that published saliency work and painting practice agree on: local
value contrast, contrast against the whole frame, and colour saturation (chroma). A cell counts for
what it has above its surroundings, so a wide area of one strong colour pulls no more than its
edges. This is a crude model, not an eye tracker: it sees contrast and not meaning, so it does not
know that a face or a figure is there. Use it to find a frame whose strongest spot is in the wrong
place, not to prove a frame is good.

Reports:
- peak: the strongest attention spot (x, y as fractions of the frame);
- nearest third: the closest rule-of-thirds intersection and its distance (fraction of the
  frame diagonal);
- balance: share of attention in the left and right halves;
- with --focus X,Y,W,H (fractions): whether the peak is inside the focus region, the attention
  density inside it relative to the rest, and any competing spot outside it scoring at least
  --compete of the peak.

Pass when, with --focus, the peak is inside the focus, the density ratio reaches
--min-ratio and there is no competing spot. Without --focus the script only reports (exit 0).
--out writes a copy of the frame with a thirds grid and the peak marked.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import traceback
import zlib
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
GRID = 64
THIRDS = [(x, y) for x in (1 / 3, 2 / 3) for y in (1 / 3, 2 / 3)]


class InputError(Exception):
    pass


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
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
        raise InputError("Only 8-bit, non-interlaced grayscale/RGB/RGBA PNGs are supported")
    bpp = CHANNELS[colour]
    raw = zlib.decompress(idat)
    stride = width * bpp
    previous = bytearray(stride)
    pixels: list[tuple[int, int, int]] = []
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
            pixels.append((px[0], px[0], px[0]) if bpp <= 2 else (px[0], px[1], px[2]))
    return width, height, pixels


def write_rgb(path: Path, width: int, height: int, pixels: list[tuple[int, int, int]]) -> None:
    rows = b"".join(b"\x00" + bytes(c for px in pixels[y * width:(y + 1) * width] for c in px)
                    for y in range(height))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(PNG_SIGNATURE + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def _lab(rgb: tuple[float, float, float]) -> tuple[float, float]:
    """Lightness (0-100) and chroma of an sRGB colour."""
    lin = [(c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
           for c in rgb]
    x = (0.4124 * lin[0] + 0.3576 * lin[1] + 0.1805 * lin[2]) / 0.95047
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    z = (0.0193 * lin[0] + 0.1192 * lin[1] + 0.9505 * lin[2]) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, math.hypot(500 * (fx - fy), 200 * (fy - fz))


def grid(width: int, height: int, pixels: list[tuple[int, int, int]]
         ) -> tuple[int, int, list[float], list[float]]:
    gw = min(GRID, width)
    gh = max(1, min(GRID, round(height * gw / width)))
    light, chroma = [], []
    for gy in range(gh):
        y0, y1 = gy * height // gh, max(gy * height // gh + 1, (gy + 1) * height // gh)
        for gx in range(gw):
            x0, x1 = gx * width // gw, max(gx * width // gw + 1, (gx + 1) * width // gw)
            sums, n = [0, 0, 0], 0
            for y in range(y0, y1, max(1, (y1 - y0) // 4)):
                for x in range(x0, x1, max(1, (x1 - x0) // 4)):
                    px = pixels[y * width + x]
                    sums[0] += px[0]
                    sums[1] += px[1]
                    sums[2] += px[2]
                    n += 1
            lab = _lab((sums[0] / n, sums[1] / n, sums[2] / n))
            light.append(lab[0])
            chroma.append(lab[1])
    return gw, gh, light, chroma


def blur(values: list[float], gw: int, gh: int, radius: int) -> list[float]:
    out = []
    for y in range(gh):
        for x in range(gw):
            total = n = 0.0
            for yy in range(max(0, y - radius), min(gh, y + radius + 1)):
                for xx in range(max(0, x - radius), min(gw, x + radius + 1)):
                    total += values[yy * gw + xx]
                    n += 1
            out.append(total / n)
    return out


def saliency(gw: int, gh: int, light: list[float], chroma: list[float]) -> list[float]:
    local = blur(light, gw, gh, max(2, gw // 12))
    mean = sum(light) / len(light)
    raw = [abs(light[i] - local[i]) + 0.5 * abs(light[i] - mean) + 0.5 * chroma[i]
           for i in range(len(light))]
    raw = blur(raw, gw, gh, 1)
    around = blur(raw, gw, gh, max(3, gw // 8))
    return [max(0.0, cell - wide) for cell, wide in zip(raw, around, strict=True)]


def parse_focus(text: str) -> tuple[float, float, float, float]:
    try:
        x, y, w, h = (float(v) for v in text.split(","))
    except ValueError as exc:
        raise InputError("--focus takes X,Y,W,H as fractions, e.g. 0.6,0.25,0.2,0.3") from exc
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 - x and 0 < h <= 1 - y):
        raise InputError("--focus must lie inside the image (fractions between 0 and 1)")
    return x, y, w, h


def analyse(width: int, height: int, pixels: list[tuple[int, int, int]], focus: str | None,
            compete: float) -> dict:
    gw, gh, light, chroma = grid(width, height, pixels)
    sal = saliency(gw, gh, light, chroma)
    peak_index = max(range(len(sal)), key=sal.__getitem__)
    px, py = (peak_index % gw + 0.5) / gw, (peak_index // gw + 0.5) / gh
    diag = math.hypot(1, height / width)
    third = min(THIRDS, key=lambda t: math.hypot(px - t[0], (py - t[1]) * height / width))
    total = sum(sal) or 1.0
    left = sum(sal[i] for i in range(len(sal)) if (i % gw) < gw / 2)
    report = {
        "width": width, "height": height,
        "peak": [round(px, 3), round(py, 3)],
        "nearest_third": [round(third[0], 3), round(third[1], 3)],
        "third_distance": round(math.hypot(px - third[0], (py - third[1]) * height / width)
                                / diag, 3),
        "centre_distance": round(math.hypot(px - 0.5, (py - 0.5) * height / width) / diag, 3),
        "balance_left_pct": round(100 * left / total, 1),
    }
    if focus:
        fx, fy, fw, fh = parse_focus(focus)

        def inside(i: int) -> bool:
            cx, cy = (i % gw + 0.5) / gw, (i // gw + 0.5) / gh
            return fx <= cx <= fx + fw and fy <= cy <= fy + fh

        cells_in = [i for i in range(len(sal)) if inside(i)]
        if not cells_in:
            raise InputError("--focus region is smaller than one analysis cell; widen it")
        cells_out = [i for i in range(len(sal)) if not inside(i)]
        density_in = sum(sal[i] for i in cells_in) / len(cells_in)
        density_out = (sum(sal[i] for i in cells_out) / len(cells_out)) if cells_out else 0.0
        top = sal[peak_index]
        rivals = []
        for i in cells_out:
            x, y = i % gw, i // gw
            neighbours = [sal[yy * gw + xx] for yy in range(max(0, y - 1), min(gh, y + 2))
                          for xx in range(max(0, x - 1), min(gw, x + 2))]
            spot = [round((x + 0.5) / gw, 3), round((y + 0.5) / gh, 3)]
            if (sal[i] >= compete * top and sal[i] >= max(neighbours)
                    and all(math.dist(spot, r) > 0.1 for r in rivals)):
                rivals.append(spot)
        report.update({
            "peak_in_focus": inside(peak_index),
            "focus_ratio": round(density_in / density_out, 2) if density_out > 1e-6 else None,
            "competing": rivals[:5],
        })
    report["_grid"] = (gw, gh, peak_index)
    return report


def overlay(width: int, height: int, pixels: list[tuple[int, int, int]], peak: list[float]
            ) -> list[tuple[int, int, int]]:
    out = [(p[0] // 2 + 40, p[1] // 2 + 40, p[2] // 2 + 40) for p in pixels]
    for t in (1 / 3, 2 / 3):
        x, y = int(t * width), int(t * height)
        for yy in range(height):
            out[yy * width + min(width - 1, x)] = (255, 255, 255)
        for xx in range(width):
            out[min(height - 1, y) * width + xx] = (255, 255, 255)
    cx, cy = int(peak[0] * width), int(peak[1] * height)
    r = max(3, min(width, height) // 30)
    for yy in range(max(0, cy - r), min(height, cy + r + 1)):
        for xx in range(max(0, cx - r), min(width, cx + r + 1)):
            if abs(math.hypot(xx - cx, yy - cy) - r) < 1.5:
                out[yy * width + xx] = (255, 60, 60)
    return out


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
    parser = argparse.ArgumentParser(description="Where does this frame pull the eye?",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("png", help="8-bit PNG capture")
    parser.add_argument("--focus", help="X,Y,W,H fractions of where the eye should go")
    parser.add_argument("--min-ratio", type=float, default=1.5,
                        help="min attention density inside focus vs outside (default 1.5)")
    parser.add_argument("--compete", type=float, default=0.85,
                        help="a spot outside focus at this share of the peak competes "
                             "(default 0.85)")
    parser.add_argument("--out", help="write the frame with a thirds grid and the peak marked")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        width, height, pixels = read_png(Path(args.png))
        report = analyse(width, height, pixels, args.focus, args.compete)
    except (InputError, zlib.error, struct.error) as exc:
        return emit(args.json, False, str(exc), {}, 2)
    report.pop("_grid")
    problems = []
    if args.focus:
        if not report["peak_in_focus"]:
            problems.append(f"the strongest spot is at {report['peak']}, outside the focus; "
                            "the eye goes there first")
        ratio = report["focus_ratio"]
        if ratio is not None and ratio < args.min_ratio:
            problems.append(f"focus holds {ratio}x the attention of the rest (min "
                            f"{args.min_ratio}); raise its contrast or calm the rest")
        if report["competing"]:
            problems.append(f"{len(report['competing'])} competing spot(s) outside the focus, "
                            f"first at {report['competing'][0]}")
    if args.out:
        write_rgb(Path(args.out), width, height, overlay(width, height, pixels, report["peak"]))
        report["overlay"] = args.out
    ok = not problems
    summary = ("The eye goes where it should." if ok and args.focus
               else "Attention map reported." if ok
               else f"{len(problems)} composition problem(s).")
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
