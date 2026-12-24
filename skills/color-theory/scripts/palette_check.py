#!/usr/bin/env python3
"""Check a game palette for value range, readability and colour-blind safety, and report the
colours a capture actually uses.

Palette file (JSON):
    {"colors": [{"name": "player", "hex": "#E8B04A", "role": "gameplay"}, ...]}
Roles: background, base, gameplay, accent, ui-text. Gameplay, accent and ui-text colours are
"key" colours: the player has to tell them apart and see them against every background.
A limited-ink palette prints its text with an ink the game already uses: give that ui-text colour
"shares": "<name of the gameplay or accent colour>", and the two are not compared.

Checks on the palette (all thresholds are common practice starting points, tune per style):
- value range: the lightest and darkest colours differ by at least --min-value-range L*;
- value separation: every key colour differs from every background by at least
  --min-value-gap L*, so it reads in grayscale (the squint test);
- hue separation: every pair of key colours differs by at least --min-delta-e (CIE76 delta E in
  CIELAB) for normal vision and --min-delta-e-cvd under simulated protanopia, deuteranopia and
  tritanopia (Machado, Oliveira and Fernandes 2009 matrices, severity 1.0);
- accents: at most --max-accents colours carry the accent role, so the accent stays special.

With --capture PNG (8-bit RGB/RGBA, as `forjia engine capture` writes), also reports the
dominant colours, mean saturation and value, and, with --accent-share, fails when more than that
share of pixels sits within delta E 12 of an accent colour (an accent used everywhere is no
accent).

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
from itertools import combinations
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROLES = {"background", "base", "gameplay", "accent", "ui-text"}
KEY_ROLES = {"gameplay", "accent", "ui-text"}
# Machado, Oliveira and Fernandes (2009), severity 1.0, applied to linear RGB.
CVD = {
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
                   (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
                     (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602),
                   (0.004733, 0.691367, 0.303900)),
}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
ACCENT_RADIUS = 12.0


class InputError(Exception):
    pass


# ---------------------------------------------------------------- colour maths

def parse_hex(text: str) -> tuple[int, int, int]:
    value = text.strip().lstrip("#")
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise InputError(f"not a #RRGGBB colour: {text!r}")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def to_linear(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_lab(r: float, g: float, b: float) -> tuple[float, float, float]:
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def rgb_to_lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    return linear_to_lab(*(to_linear(c) for c in rgb))


def simulate(rgb: tuple[int, int, int], kind: str) -> tuple[float, float, float]:
    lin = [to_linear(c) for c in rgb]
    m = CVD[kind]
    out = [min(1.0, max(0.0, sum(m[i][j] * lin[j] for j in range(3)))) for i in range(3)]
    return linear_to_lab(*out)


def delta_e(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return math.dist(a, b)


def hue_and_chroma(lab: tuple[float, float, float]) -> tuple[float, float]:
    return math.degrees(math.atan2(lab[2], lab[1])) % 360, math.hypot(lab[1], lab[2])


def harmony(hues: list[float]) -> str:
    """Name the scheme of the saturated colours' hues (informational)."""
    if len(hues) < 2:
        return "monochrome"
    spread = max(_angle(a, b) for a, b in combinations(hues, 2))
    if spread <= 40:
        return "monochrome or analogous (one hue family)"
    if spread <= 90:
        return "analogous (neighbouring hues)"
    if len(hues) >= 3 and all(any(abs(_angle(a, b) - 120) <= 25 for b in hues) for a in hues):
        return "triadic (three hues about 120 degrees apart)"
    if any(abs(_angle(a, b) - 180) <= 30 for a, b in combinations(hues, 2)):
        return "complementary or split-complementary (opposite hues)"
    return "mixed (no classic scheme; check that one hue dominates)"


def _angle(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


# ---------------------------------------------------------------- PNG reading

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


# ---------------------------------------------------------------- checks

def load_palette(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    colors = data.get("colors") if isinstance(data, dict) else None
    if not isinstance(colors, list) or len(colors) < 2:
        raise InputError("palette needs a 'colors' list with at least two entries")
    out = []
    for index, item in enumerate(colors):
        if not isinstance(item, dict) or "hex" not in item:
            raise InputError(f"colour {index + 1} needs a 'hex' value")
        role = str(item.get("role", "base"))
        if role not in ROLES:
            raise InputError(f"colour {index + 1}: role must be one of {', '.join(sorted(ROLES))}")
        rgb = parse_hex(str(item["hex"]))
        shares = item.get("shares")
        if shares is not None and role != "ui-text":
            raise InputError(f"colour {index + 1}: only a ui-text colour may have 'shares'")
        out.append({"shares": shares, "name": str(item.get("name", item["hex"])), "hex": str(item["hex"]).upper(),
                    "role": role, "rgb": rgb, "lab": rgb_to_lab(rgb)})
    inks = {c["name"] for c in out if c["role"] in KEY_ROLES - {"ui-text"}}
    for color in out:
        if color["shares"] is not None and color["shares"] not in inks:
            raise InputError(f"{color['name']}: 'shares' must name a gameplay or accent colour; "
                             f"got {color['shares']!r}")
    return out


def check_palette(colors: list[dict], args: argparse.Namespace) -> tuple[dict, list[str]]:
    problems: list[str] = []
    values = [c["lab"][0] for c in colors]
    value_range = max(values) - min(values)
    if value_range < args.min_value_range:
        problems.append(f"value range is {value_range:.0f} L* (min {args.min_value_range}); "
                        "add a darker dark or a lighter light")
    keys = [c for c in colors if c["role"] in KEY_ROLES]
    backgrounds = [c for c in colors if c["role"] == "background"]
    for key in keys:
        for bg in backgrounds:
            gap = abs(key["lab"][0] - bg["lab"][0])
            if gap < args.min_value_gap:
                problems.append(f"{key['name']} vs background {bg['name']}: value gap "
                                f"{gap:.0f} L* (min {args.min_value_gap}); it vanishes in "
                                "grayscale")
    worst = {}
    for a, b in combinations(keys, 2):
        if a["name"] == b["shares"] or b["name"] == a["shares"]:
            continue
        normal = delta_e(a["lab"], b["lab"])
        if normal < args.min_delta_e:
            problems.append(f"{a['name']} vs {b['name']}: delta E {normal:.1f} (min "
                            f"{args.min_delta_e}); too alike")
        for kind in CVD:
            d = delta_e(simulate(a["rgb"], kind), simulate(b["rgb"], kind))
            if d < worst.get(kind, (1e9,))[0]:
                worst[kind] = (round(d, 1), f"{a['name']}/{b['name']}")
            if d < args.min_delta_e_cvd:
                problems.append(f"{a['name']} vs {b['name']}: delta E {d:.1f} under {kind} "
                                f"(min {args.min_delta_e_cvd}); add a value or shape "
                                "difference")
    accents = [c["name"] for c in colors if c["role"] == "accent"]
    if len(accents) > args.max_accents:
        problems.append(f"{len(accents)} accent colours (max {args.max_accents}); an accent "
                        "used for many things stops guiding the eye")
    saturated = [hue_and_chroma(c["lab"])[0] for c in colors if hue_and_chroma(c["lab"])[1] > 20]
    report = {
        "colors": [{"name": c["name"], "hex": c["hex"], "role": c["role"],
                    "value": round(c["lab"][0], 1),
                    "chroma": round(hue_and_chroma(c["lab"])[1], 1)} for c in colors],
        "value_range": round(value_range, 1),
        "harmony": harmony(saturated),
        "closest_pair_cvd": {k: {"delta_e": v[0], "pair": v[1]} for k, v in worst.items()},
    }
    return report, problems


def check_capture(path: Path, accents: list[dict], share_limit: float | None
                  ) -> tuple[dict, list[str]]:
    width, height, pixels = read_png(path)
    step = max(1, (width * height) // 40000)
    sample = pixels[::step]
    buckets: dict[tuple[int, int, int], int] = {}
    total_chroma = total_value = 0.0
    accent_hits = 0
    accent_labs = [a["lab"] for a in accents]
    cache: dict[tuple[int, int, int], tuple[float, float, float]] = {}
    for rgb in sample:
        lab = cache.get(rgb)
        if lab is None:
            lab = cache[rgb] = rgb_to_lab(rgb)
        total_value += lab[0]
        total_chroma += math.hypot(lab[1], lab[2])
        key = (rgb[0] >> 4, rgb[1] >> 4, rgb[2] >> 4)
        buckets[key] = buckets.get(key, 0) + 1
        if accent_labs and min(delta_e(lab, a) for a in accent_labs) <= ACCENT_RADIUS:
            accent_hits += 1
    count = len(sample)
    dominant = sorted(buckets.items(), key=lambda kv: -kv[1])[:6]
    report = {
        "capture": str(path), "width": width, "height": height,
        "mean_value": round(total_value / count, 1),
        "mean_chroma": round(total_chroma / count, 1),
        "dominant": [{"hex": "#" + "".join(f"{c * 16 + 8:02X}" for c in key),
                      "share_pct": round(100 * n / count, 1)} for key, n in dominant],
    }
    problems = []
    if accent_labs:
        share = 100 * accent_hits / count
        report["accent_share_pct"] = round(share, 2)
        if share_limit is not None and share > share_limit:
            problems.append(f"accent colours cover {share:.1f}% of the capture (max "
                            f"{share_limit}%); keep them for goals and danger")
    return report, problems


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []):
            print(f"  - {line}")
        for key in ("value_range", "harmony", "closest_pair_cvd", "capture"):
            if key in data:
                print(f"  {key}: {data[key]}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Palette and capture colour check.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("palette", help="palette JSON (see the module docstring)")
    parser.add_argument("--capture", help="8-bit PNG capture to report on")
    parser.add_argument("--accent-share", type=float,
                        help="max %% of capture pixels near an accent colour (e.g. 10)")
    parser.add_argument("--min-value-range", type=float, default=60.0)
    parser.add_argument("--min-value-gap", type=float, default=20.0)
    parser.add_argument("--min-delta-e", type=float, default=20.0)
    parser.add_argument("--min-delta-e-cvd", type=float, default=10.0)
    parser.add_argument("--max-accents", type=int, default=2)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        colors = load_palette(Path(args.palette))
        report, problems = check_palette(colors, args)
        if args.capture:
            accents = [c for c in colors if c["role"] == "accent"]
            capture, more = check_capture(Path(args.capture), accents, args.accent_share)
            report["capture"] = capture
            problems += more
        elif args.accent_share is not None:
            raise InputError("--accent-share needs --capture")
    except (InputError, zlib.error, struct.error) as exc:
        return emit(args.json, False, str(exc), {}, 2)
    ok = not problems
    summary = "Palette reads in value, hue and for colour-blind players." if ok \
        else f"{len(problems)} colour problem(s)."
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
