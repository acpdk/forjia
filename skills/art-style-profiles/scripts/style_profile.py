#!/usr/bin/env python3
"""Read the art style profile of a game and check captures against it.

The profiles live in ../assets/profiles.json: one per style family (pixel art, illustrated 2D,
low poly, cartoon, toon, hand-painted, voxel, retro 3D, realistic, stylised realism, anime 3D,
HD-2D, vector and flat, silhouette, painterly 3D, papercraft, noir, faithful 8 and 16-bit
console), each with the 2D/3D modes it suits, budgets per device, the engines that fit it, how to
reach it in the others, and the measurable checks for a capture.

Subcommands (each prints one JSON object with --json):
  list                             the families and their one-line traits
  show FAMILY [--device D] [--engine E] [--dims X]
                                   the profile's budgets for the device, the shader skills that
                                   build its look (plus the engine's shader skill with --engine),
                                   whether the 2D/3D mode fits it, and how to reach the look in
                                   an engine where it takes extra work (a note, never a warning)
  brief FILE                       the brief (.forjia/brief.json) or answers file names a known
                                   "style_family" that suits its "dims"
  check CAPTURE.png --family F [--region X,Y,W,H]
                                   colour count, saturation, value spread and, for pixel art,
                                   whether every edge lands on one whole-number pixel grid

The thresholds are starting points (common practice), not published figures. A capture that
mixes UI with the scene can fail the pixel grid; pass --region (fractions of the image) to
measure the scene only.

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

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROFILES = Path(__file__).resolve().parents[1] / "assets" / "profiles.json"
DEVICES = ("pc", "mobile")
DIMS = ("2d", "2.5d", "3d")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
GRID_SCALES = range(12, 1, -1)  # whole-number scales tried, largest first
GRID_SHARE = 0.9  # share of colour edges that must land on the grid (common practice)
SAMPLE_LINES = 240  # rows and columns sampled for the grid test
ENGINE_SHADERS = {"godot": "godot-shaders", "unity": "unity-shaders",
                  "unreal": "unreal-materials", "threejs": "threejs-tsl"}


class InputError(Exception):
    pass


def families() -> dict:
    return json.loads(PROFILES.read_text(encoding="utf-8"))["families"]


def shader_skills(profile: dict, engine: str | None) -> list[str]:
    """The family's shader skills, then the engine's own shader skill when it has one."""
    skills = list(profile.get("shaders", []))
    extra = ENGINE_SHADERS.get((engine or "").lower())
    return [*skills, extra] if extra and extra not in skills else skills


def family_problems(family, dims) -> list[str]:
    """Problems with a brief's style family; imported by game-orchestrator's check-brief."""
    known = families()
    if family not in known:
        return [f"'style_family' must be one of {', '.join(known)}; got {family!r} "
                "(art-style-profiles)"]
    if dims in DIMS and dims not in known[family]["dims"]:
        return [f"'style_family' {family} suits {', '.join(known[family]['dims'])}, "
                f"not {dims}; pick another family or change 'dims'"]
    return []


def engine_notes(family: str, engine: str | None) -> list[str]:
    """How to reach the family's look in an engine where it takes extra work. The engine never
    changes the look the person asked for, so this is a recipe, not a warning."""
    how = families()[family]["engine"]["extra_work"].get(engine or "")
    if how:
        return [f"{family} in {engine} takes extra work; keep the look and the engine, and "
                f"use: {how}"]
    return []


# ---------------------------------------------------------------- PNG


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Width, height and one RGB tuple per pixel, row by row (alpha is dropped)."""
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
        raise InputError(f"{path.name} has no IHDR chunk")
    width, height, depth, colour, _, _, interlace = header
    if depth != 8 or colour not in CHANNELS or interlace:
        raise InputError(f"{path.name}: only 8-bit, non-interlaced grey, RGB, grey+alpha or "
                         "RGBA PNGs are read")
    step = CHANNELS[colour]
    stride = width * step
    raw = zlib.decompress(idat)
    pixels: list[tuple[int, int, int]] = []
    previous = bytearray(stride)
    for row in range(height):
        kind = raw[row * (stride + 1)]
        line = bytearray(raw[row * (stride + 1) + 1:(row + 1) * (stride + 1)])
        for i in range(stride):
            left = line[i - step] if i >= step else 0
            up = previous[i]
            corner = previous[i - step] if i >= step else 0
            add = (0, left, up, (left + up) // 2, _paeth(left, up, corner))[kind] \
                if kind <= 4 else None
            if add is None:
                raise InputError(f"{path.name}: unknown PNG filter {kind}")
            line[i] = (line[i] + add) & 0xFF
        for x in range(width):
            px = line[x * step:(x + 1) * step]
            pixels.append((px[0], px[0], px[0]) if step <= 2 else (px[0], px[1], px[2]))
        previous = line
    return width, height, pixels


def crop(width, height, pixels, region):
    if not region:
        return width, height, pixels
    x, y, w, h = region
    left, top = int(x * width), int(y * height)
    right, bottom = min(width, left + max(1, int(w * width))), \
        min(height, top + max(1, int(h * height)))
    rows = [pixels[r * width + left:r * width + right] for r in range(top, bottom)]
    return right - left, bottom - top, [p for row in rows for p in row]


# ---------------------------------------------------------------- measures


def saturation(rgb) -> float:
    high, low = max(rgb), min(rgb)
    return 0.0 if high == 0 else (high - low) / high


def luma(rgb) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def percentile(sorted_values, share):
    return sorted_values[min(len(sorted_values) - 1, int(share * len(sorted_values)))]


def edge_positions(width, height, pixels, horizontal: bool) -> list[int]:
    """Positions along one axis where the colour changes, on evenly spaced sample lines."""
    lines, length = (height, width) if horizontal else (width, height)
    spacing = max(1, lines // SAMPLE_LINES)
    found = []
    for line in range(0, lines, spacing):
        for pos in range(1, length):
            here = pixels[line * width + pos] if horizontal else pixels[pos * width + line]
            before = pixels[line * width + pos - 1] if horizontal \
                else pixels[(pos - 1) * width + line]
            if here != before:
                found.append(pos)
    return found


def grid_scale(width, height, pixels) -> tuple[int, float]:
    """Largest whole-number scale whose grid holds GRID_SHARE of the colour edges on both axes."""
    axes = [edge_positions(width, height, pixels, h) for h in (True, False)]
    if not all(axes):
        return 1, 0.0
    for scale in GRID_SCALES:
        shares = []
        for edges in axes:
            counts = [0] * scale
            for pos in edges:
                counts[pos % scale] += 1
            shares.append(max(counts) / len(edges))
        if min(shares) >= GRID_SHARE:
            return scale, round(min(shares), 3)
    return 1, 0.0


def measure(width, height, pixels, want_grid: bool) -> dict:
    values = sorted(luma(p) for p in pixels)
    result = {
        "width": width, "height": height,
        "colours": len(set(pixels)),
        "mean_saturation": round(sum(saturation(p) for p in pixels) / len(pixels), 3),
        "value_spread": round(percentile(values, 0.95) - percentile(values, 0.05), 1),
    }
    if want_grid:
        result["grid_scale"], result["grid_share"] = grid_scale(width, height, pixels)
    return result


def capture_problems(found: dict, checks: dict) -> list[str]:
    problems = []
    if checks.get("pixel_grid") and found.get("grid_scale", 1) < 2:
        problems.append("edges do not sit on one whole-number pixel grid: check nearest "
                        "filtering, integer scaling and pixel snapping, or crop out the UI "
                        "with --region")
    if "max_colours" in checks and found["colours"] > checks["max_colours"]:
        problems.append(f"{found['colours']} colours, more than {checks['max_colours']}: "
                        "filtering, blending or an off-palette asset")
    if "min_saturation" in checks and found["mean_saturation"] < checks["min_saturation"]:
        problems.append(f"mean saturation {found['mean_saturation']} under "
                        f"{checks['min_saturation']}: the tonemapper, fog or grading washes "
                        "the palette out")
    if "max_saturation" in checks and found["mean_saturation"] > checks["max_saturation"]:
        problems.append(f"mean saturation {found['mean_saturation']} over "
                        f"{checks['max_saturation']}: colour leaks outside the accent; grade "
                        "to greyscale and keep colour to the accent mask")
    if "min_value_spread" in checks and found["value_spread"] < checks["min_value_spread"]:
        problems.append(f"value spread {found['value_spread']} under "
                        f"{checks['min_value_spread']}: the frame is flat; separate the "
                        "player, the path and the background in light and dark")
    return problems


# ---------------------------------------------------------------- commands


def parse_region(text: str | None):
    if not text:
        return None
    try:
        values = [float(v) for v in text.split(",")]
    except ValueError as error:
        raise InputError("--region takes X,Y,W,H as fractions from 0 to 1") from error
    if len(values) != 4 or not all(0 <= v <= 1 for v in values) or values[2] <= 0 \
            or values[3] <= 0:
        raise InputError("--region takes X,Y,W,H as fractions from 0 to 1")
    return values


def run(args) -> tuple[bool, dict]:
    known = families()
    if args.command == "list":
        return True, {"families": {k: {"label": v["label"], "dims": v["dims"],
                                       "traits": v["traits"]} for k, v in known.items()}}
    if args.command == "show":
        problems = family_problems(args.family, args.dims)
        if args.family not in known:
            raise InputError(problems[0])
        profile = known[args.family]
        data = {"family": args.family, "label": profile["label"], "traits": profile["traits"],
                "dims": profile["dims"], "device": args.device,
                "budgets": profile["budgets"][args.device], "engine": profile["engine"],
                "checks": profile["checks"],
                "shaders": shader_skills(profile, args.engine),
                "world": profile.get("world", []), "problems": problems,
                "notes": engine_notes(args.family, args.engine)}
        return not problems, data
    if args.command == "brief":
        path = Path(args.file)
        if not path.is_file():
            raise InputError(f"File not found: {path}")
        try:
            brief = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise InputError(f"{path.name} is not JSON: {error}") from error
        if not isinstance(brief, dict):
            raise InputError(f"{path.name} must hold a JSON object")
        if isinstance(brief.get("game"), dict):  # answers file for forjia project init
            brief = {**brief["game"], "engine": (brief.get("engine") or {}).get("name")}
        family = brief.get("style_family")
        problems = family_problems(family, brief.get("dims"))
        notes = engine_notes(family, brief.get("engine")) if not problems else []
        return not problems, {"style_family": family, "problems": problems,
                              "notes": notes}
    # check
    if args.family not in known:
        raise InputError(family_problems(args.family, None)[0])
    checks = known[args.family]["checks"]
    width, height, pixels = crop(*read_png(Path(args.capture)), parse_region(args.region))
    found = measure(width, height, pixels, bool(checks.get("pixel_grid")))
    problems = capture_problems(found, checks)
    return not problems, {"family": args.family, "capture": args.capture, "measures": found,
                          "checks": checks, "problems": problems}


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = main.add_subparsers(dest="command", required=True)
    for name in ("list", "show", "brief", "check"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--json", action="store_true", help="print JSON")
        if name == "show":
            cmd.add_argument("family")
            cmd.add_argument("--device", choices=DEVICES, default="pc")
            cmd.add_argument("--engine", help="the game.yaml engine name")
            cmd.add_argument("--dims", choices=DIMS)
        elif name == "brief":
            cmd.add_argument("file")
        elif name == "check":
            cmd.add_argument("capture")
            cmd.add_argument("--family", required=True)
            cmd.add_argument("--region", help="X,Y,W,H as fractions of the image")
    return main


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        ok, data = run(args)
    except (InputError, OSError, zlib.error, struct.error) as error:
        print(json.dumps({"ok": False, "error": str(error)}) if args.json
              else f"error: {error}", file=sys.stdout if args.json else sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"ok": ok, **data}, indent=2))
    else:
        for problem in data.get("problems", []):
            print(f"problem: {problem}")
        for note in data.get("notes", []):
            print(f"note: {note}")
        if args.command in ("list", "show") or ok:
            print(json.dumps(data, indent=2))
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
