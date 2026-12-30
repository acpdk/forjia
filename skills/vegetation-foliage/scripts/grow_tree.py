#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=13.0.0,<14"]
# ///
"""Grow a tree from the description of its species and write it as a GLB for any engine.

Usage:
  python grow_tree.py SPECIES.json --out tree.glb [--seed N] [--detail 1,0.4,0.15] [--dry-run]

The tree grows year by year: each bud gets light or shade, the lit ones branch and the dark ones
die, so the crown, the bare inside and the trunk come out of the species and of its neighbours.
The same species and seed give the same tree; each seed gives another one.

SPECIES.json has `grow`, `wood`, `leaves`, `bark` and `stand`, all optional; assets/trees/ has one
of each kind and references/growing-trees.md says what every value does. Pictures are relative to
that file. `stand` is a list of [x, z] in metres: trees that grow together, one GLB each.
--detail gives one GLB for each number: 1 is the whole tree, less is the same tree with fewer
triangles, for far away. --dry-run grows and measures, and writes nothing.
Prints one JSON line. Exit codes: 0 written, 2 bad input. Pillow is needed only for the relief of
the bark.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from array import array
from pathlib import Path

import tree_glb
import tree_growth
import tree_leaves
import tree_wood

try:
    from PIL import Image
except ImportError:  # only the relief of the bark needs it
    Image = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BARK = {"tile_m": 0.8, "colour": None, "normal": None, "rough": None, "height": None,
        "tint": [0.32, 0.25, 0.19]}
LEAF_LOOK = {"sheet": None, "cutoff": 0.45, "tint": [0.13, 0.22, 0.06]}
LIMITS = {
    "height": (2, 40), "years": (1, 300), "step": (0.05, 1), "vigour": (0.1, 10),
    "longest": (1, 12), "side_step": (0.1, 2), "lead_young": (0, 1), "lead_old": (0, 1),
    "angle": (0, 150), "buds": (0, 4), "whorl": (0, 8), "trunk_buds": (-1, 4), "uneven": (0, 1.5),
    "flat": (0, 1), "shade": (0, 2),
    "shade_fade": (1.01, 10), "bare_trunk": (0, 39), "widest": (0.5, 99), "twig": (0.001, 0.05),
    "pipe": (1.5, 4), "sag": (0, 5), "broken": (0, 1), "most_nodes": (100, 400_000),
    "roots": (0, 12), "bump": (0, 0.5), "gnarl": (0, 1.5), "scars": (0, 1), "relief_m": (0, 0.1),
    "thick": (0.02, 5), "thinnest": (0, 0.1), "tile_m": (0.05, 20), "size": (0.01, 2),
    "per_node": (0, 20), "cutoff": (0.05, 0.95),
}
WHOLE = {"years", "longest", "buds", "whorl", "trunk_buds", "roots", "most_nodes", "patience"}
MOST_CELLS = 30_000_000   # cells of the light grid: 240 MB
MOST_TREES = 30
HEIGHTS = 512             # px that the picture of heights is reduced to


class InputError(ValueError):
    pass


def number(value, name: str, low=0.0, high=100.0) -> float:
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not low <= value <= high:
        raise InputError(f"{name} must be a number from {low} to {high}")
    return value


def filled(section: dict, name: str, defaults: dict) -> dict:
    """The defaults with what the species says over them, checked."""
    if not isinstance(section, dict):
        raise InputError(f"{name} must be an object")
    unknown = sorted(set(section) - set(defaults))
    if unknown:
        raise InputError(f"{name} has no {', '.join(unknown)}; it has {', '.join(defaults)}")
    out = dict(defaults)
    for key, value in section.items():
        usual, full = defaults[key], f"{name}.{key}"
        if isinstance(usual, bool):
            if not isinstance(value, bool):
                raise InputError(f"{full} must be true or false")
        elif isinstance(usual, list):
            if not isinstance(value, list) or len(value) != 3:
                raise InputError(f"{full} must be three numbers from 0 to 1")
            value = [number(part, full, 0, 1) for part in value]
        elif usual is None:
            if not isinstance(value, str) or not value:
                raise InputError(f"{full} must be the path of a file")
        else:
            value = number(value, full, *LIMITS.get(key, (0, 100)))
            value = int(value) if key in WHOLE else float(value)
        out[key] = value
    return out


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path} must be a JSON object")
    return data


def picture(path: Path) -> bytes:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise InputError(f"cannot read the picture {path}: {exc}") from exc
    if not data.startswith((b"\x89PNG", b"\xff\xd8\xff")):
        raise InputError(f"{path} must be a PNG or a JPEG: a GLB takes no other")
    return data


def heights(path: Path) -> tuple[int, bytes]:
    if Image is None:
        raise InputError("bark.height needs Pillow: run the script with `uv run`, install "
                         "Pillow 13 or leave bark.height out")
    try:
        with Image.open(path) as image:
            deep = image.convert("F").resize((HEIGHTS, HEIGHTS), Image.Resampling.BOX)
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise InputError(f"cannot read the picture {path}: {exc}") from exc
    values = array("f", deep.tobytes())
    ordered = sorted(values)   # a few stray pixels must not flatten the rest
    low, high = ordered[len(ordered) // 100], ordered[-len(ordered) // 100]
    scale = 255 / max(high - low, 1e-6)
    return HEIGHTS, bytes(max(0, min(255, int((v - low) * scale))) for v in values)


def read_sheet(path: Path) -> tuple[dict, bytes]:
    """What leaf_sheet.py wrote: the cells and the picture."""
    data = read_json(path)
    cells = int(number(data.get("cells"), "cells of the sheet", 1, 10_000))
    grid = int(number(data.get("grid"), "grid of the sheet", 1, 100))
    widths = data.get("widths")
    if not isinstance(widths, list) or len(widths) != cells or cells > grid * grid:
        raise InputError(f"{path} must have one width for each cell")
    widths = [number(wide, "widths of the sheet", 0.001, 1) for wide in widths]
    if not isinstance(data.get("picture"), str):
        raise InputError(f"{path} must name its picture")
    return ({"cells": cells, "grid": grid, "widths": widths},
            picture(path.parent / data["picture"]))


def read_stand(value, grow: dict) -> list[tuple[float, float]]:
    if not isinstance(value, list) or not 1 <= len(value) <= MOST_TREES:
        raise InputError(f"stand must be a list of 1 to {MOST_TREES} places [x, z]")
    spots = []
    for spot in value:
        if not isinstance(spot, list) or len(spot) != 2:
            raise InputError("each place of stand must be [x, z] in metres")
        spots.append(tuple(number(part, "a place of stand", -100, 100) for part in spot))
    # The grid is around the middle of the stand, wherever the species puts it.
    x, z = (sum(spot[k] for spot in spots) / len(spots) for k in (0, 1))
    far = max(math.dist(spot, (x, z)) for spot in spots) + min(grow["height"], grow["widest"] + 2)
    if (2 * far / tree_growth.CELL) ** 2 * grow["height"] / tree_growth.CELL > MOST_CELLS:
        raise InputError("the stand is too big to grow at once: put the trees closer, lower "
                         "grow.height or grow.widest, or grow it in parts")
    return spots


def read_species(path: Path) -> dict:
    data = read_json(path)
    known = {"grow", "wood", "leaves", "bark", "stand", "about"}
    if set(data) - known:
        raise InputError(f"a species has only {', '.join(sorted(known))}")
    grow = filled(data.get("grow", {}), "grow", tree_growth.DEFAULTS)
    if grow["bare_trunk"] > grow["height"] * 0.7:
        raise InputError("grow.bare_trunk leaves no room for the crown in grow.height")
    bark = filled(data.get("bark", {}), "bark", BARK)
    leaves = filled(data.get("leaves", {}), "leaves", tree_leaves.DEFAULTS | LEAF_LOOK)
    folder = path.parent
    pictures = {key: picture(folder / bark[key]) for key in ("colour", "normal", "rough")
                if bark[key]}
    cells, sheet = read_sheet(folder / leaves["sheet"]) if leaves["sheet"] else (None, None)
    return {
        "grow": grow, "leaves": leaves, "cells": cells,
        "wood": filled(data.get("wood", {}), "wood", tree_wood.DEFAULTS),
        "stand": read_stand(data.get("stand", [[0, 0]]), grow),
        "bark": {"tile_m": bark["tile_m"],
                 "heights": heights(folder / bark["height"]) if bark["height"] else None},
        "looks": ({"name": "bark", "colour": [1, 1, 1] if bark["colour"] else bark["tint"],
                   "roughness": 0.9, "picture": pictures.get("colour"),
                   "normal": pictures.get("normal"), "rough": pictures.get("rough")},
                  {"name": "leaves", "colour": [1, 1, 1] if sheet else leaves["tint"],
                   "roughness": 0.62, "two_sided": True, "picture": sheet,
                   "cutoff": leaves["cutoff"] if sheet else None}),
    }


def parse_detail(text: str) -> list[float]:
    try:
        steps = [float(part) for part in text.split(",")]
    except ValueError:
        steps = []
    if not 1 <= len(steps) <= 6 or not all(0.03 <= step <= 1 for step in steps):
        raise InputError("--detail must be up to 6 numbers from 0.03 to 1, such as 1,0.4,0.15")
    return steps


def grown(species: dict, seed: int):
    spots = species["stand"]
    middle = [sum(spot[k] for spot in spots) / len(spots) for k in (0, 1)]
    return tree_growth.grow(species["grow"],
                            [(x - middle[0], z - middle[1]) for x, z in spots], seed)


def make(species: dict, tree, which: int, about: dict) -> tuple[bytes, dict]:
    """The GLB of one tree of the stand, with its foot at the origin, and its measures."""
    rules, x_z = species["grow"], tree.point[which]
    about = about | {"origin": x_z, "twig": rules["twig"], "flat": rules["flat"]}
    wood = tree_wood.Wood(tree, which, species["wood"], species["bark"], about).make()
    leaves = tree_leaves.make(tree, which, species["leaves"], species["cells"], about)
    name = about["name"]
    points = [tree.point[i] for i, root in enumerate(tree.root)
              if root == which and not tree.dead[i]]
    sides = [max(p[k] for p in points) - min(p[k] for p in points) for k in (0, 2)]
    return (tree_glb.build(name, list(zip((wood, leaves), species["looks"], strict=True))),
            {"height_m": round(max(p[1] for p in points), 2), "width_m": round(max(sides), 2),
             "crown_radius_m": round(max(math.hypot(p[0] - x_z[0], p[2] - x_z[2])
                                         for p in points), 2),
             "trunk_m": round(tree.radius[which] * 2, 2), "wood_triangles": wood.triangles,
             "leaf_triangles": leaves.triangles})


def name_of(out: Path, which: int, step: int, counts: tuple[int, int]) -> Path:
    trees, steps = counts
    name = out.stem + (f"-{which + 1}" if trees > 1 else "") + (f"-lod{step}" if steps > 1 else "")
    return out.with_name(name + ".glb")


def warnings_of(species: dict, tree, rows: list[dict]) -> list[str]:
    said, grow = [], species["grow"]
    if len(tree.point) >= grow["most_nodes"]:
        said.append("it stopped growing at grow.most_nodes: raise grow.dies_below, or grow.step")
    elif rows[0]["height_m"] < grow["height"] * 0.7 and not grow["broken"]:
        said.append("it stayed short: raise grow.vigour or grow.lead_young, or grow.years")
    if species["leaves"]["per_node"] > 0 and not species["cells"]:
        said.append("leaves have no picture: they are plain; make a sheet with leaf_sheet.py")
    elif species["leaves"]["per_node"] > 0 and not rows[0]["leaf_triangles"]:
        said.append("no leaf came out: raise leaves.per_node or leaves.years")
    if not species["looks"][0]["picture"]:
        said.append("the bark has no picture: give bark.colour, bark.normal and bark.height")
    return said


def answer(ok: bool, summary: str, data=None, warnings=(), following=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data or {},
                      "warnings": list(warnings), "next": following}))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("species", help="JSON with the description")
    parser.add_argument("--out", required=True, help="GLB to write")
    parser.add_argument("--seed", type=int, default=1, help="another number, another tree")
    parser.add_argument("--detail", default="1", help="one GLB for each, from 0.03 to 1")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    out, rows = Path(args.out), []
    try:
        if out.suffix.lower() != ".glb":
            raise InputError("--out must end in .glb")
        steps, species = parse_detail(args.detail), read_species(Path(args.species))
        tree, years = grown(species, args.seed)
        for which, spot in enumerate(species["stand"]):
            for step, detail in enumerate(steps):
                path = name_of(out, which, step, (len(species["stand"]), len(steps)))
                about = {"detail": detail, "seed": args.seed, "years": years, "name": path.stem}
                data, row = make(species, tree, which, about)
                if not args.dry_run:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                rows.append({"file": str(path), "place": list(spot), "detail": detail, **row,
                             "mb": round(len(data) / 1e6, 2)})
    except (InputError, OSError) as exc:
        return answer(False, str(exc))
    first = rows[0]
    return answer(True, f"{'Would write' if args.dry_run else 'Wrote'} {len(rows)} GLB after "
                        f"{years} years; the first is {first['height_m']} m tall with "
                        f"{first['wood_triangles'] + first['leaf_triangles']} triangles.",
                  {"years": years, "trees": rows}, warnings_of(species, tree, rows),
                  "look at it in the engine from near and from far, next to a person for its size")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
