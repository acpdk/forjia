"""The spec of a sprite: reading it and refusing a bad one. The format is in
references/sprite-kit-spec.md. Not a command."""

from __future__ import annotations

import json
import math
from pathlib import Path

from sprite_sheet import HEX, LEVELS, InputError, ramp

SHAPES = {"ellipse": {"at", "r"}, "limb": {"path"}, "poly": {"points", "bevel"},
          "pixels": {"at", "rows"}}
COMMON = {"shape", "note", "bone", "colour", "z", "group", "shade", "flat", "rot", "only", "dither"}
SPEC_KEYS = {"name", "about", "size", "pivot", "light", "outline", "palette", "rig", "bones",
             "parts", "clips", "fps", "style", "accent"}
MAX_SIDE = 256


def read_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the spec {path}: {exc}") from exc
    if not isinstance(spec, dict) or not isinstance(spec.get("parts"), list) or not spec["parts"]:
        raise InputError("a kit spec is an object with a list of 'parts'")
    unknown = sorted(set(spec) - SPEC_KEYS)
    if unknown:
        raise InputError(f"unknown keys {', '.join(unknown)}")
    size = numbers(spec.get("size", [32, 32]), "size", 2)
    if not all(4 <= s <= MAX_SIDE and s == int(s) for s in size):
        raise InputError(f"size must be two whole numbers from 4 to {MAX_SIDE}")
    spec["size"] = [int(s) for s in size]
    spec["pivot"] = [int(v) for v in numbers(spec.get("pivot", [size[0] // 2, size[1] - 1]),
                                             "pivot", 2)]
    if spec.get("outline", "colour") not in ("colour", "dark", "ink", "none"):
        raise InputError("outline must be colour, dark, ink or none")
    palette = spec.get("palette")
    if not isinstance(palette, dict) or not palette or not all(
            HEX.fullmatch(str(c)) for v in palette.values()
            for c in (v if isinstance(v, list) and len(v) == LEVELS else [v])):
        raise InputError(f"palette must map names to #rrggbb or to {LEVELS} of them, dark to light")
    # a hand-picked ramp keeps its five colours; its fourth is the colour itself
    spec["ramps"] = {n: v if isinstance(v, list) else ramp(v.lower()) for n, v in palette.items()}
    spec["palette"] = {n: v[3] if isinstance(v, list) else v for n, v in palette.items()}
    for i, part in enumerate(spec["parts"]):
        check_part(i, part, spec)
    return spec


def numbers(value, what: str, size: int) -> list[float]:
    if not isinstance(value, list) or len(value) != size or not all(
            isinstance(v, (int, float)) and math.isfinite(v) for v in value):
        raise InputError(f"{what} must be {size} numbers")
    return [float(v) for v in value]


def check_part(i: int, part: dict, spec: dict) -> None:
    label = f"part {i}" + (f" ({part['note']})" if part.get("note") else "")
    kind = part.get("shape")
    if kind not in SHAPES:
        raise InputError(f"{label}: shape must be one of {', '.join(SHAPES)}")
    unknown = sorted(set(part) - COMMON - SHAPES[kind])
    if unknown:
        raise InputError(f"{label}: unknown keys {', '.join(unknown)}")
    if kind != "pixels" and part.get("colour") not in spec["palette"]:
        raise InputError(f"{label}: colour must be one of {', '.join(spec['palette'])}")
    if part.get("bone") is not None and part["bone"] not in spec.get("bones", {}):
        raise InputError(f"{label}: no bone {part['bone']!r}")
    if kind == "ellipse":
        numbers(part.get("at"), f"{label}: at", 2)
        if min(numbers(part.get("r"), f"{label}: r", 2)) <= 0:
            raise InputError(f"{label}: r must be above 0")
    elif kind == "limb":
        rows = part.get("path")
        if not isinstance(rows, list) or len(rows) < 2:
            raise InputError(f"{label}: path needs two or more [x, y, radius] points")
        for row in rows:
            numbers(row, f"{label}: path point", 3)
    elif kind == "poly":
        rows = part.get("points")
        if not isinstance(rows, list) or len(rows) < 3:
            raise InputError(f"{label}: points needs three or more [x, y] points")
        for row in rows:
            numbers(row, f"{label}: point", 2)
    else:
        numbers(part.get("at"), f"{label}: at", 2)
        rows = part.get("rows")
        if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows):
            raise InputError(f"{label}: rows is a list of lists of 'colour:shade', or null")
        for cell in (c for row in rows for c in row if c):
            pixel_colour(cell, spec, label)


def pixel_colour(cell: str, spec: dict, label: str) -> tuple[str, int]:
    name, _, level = str(cell).partition(":")
    if name not in spec["palette"] or not (level or "3").isdigit() or int(level or 3) >= LEVELS:
        raise InputError(f"{label}: {cell!r} is not a palette name with a shade 0-{LEVELS - 1}")
    return name, int(level or 3)
