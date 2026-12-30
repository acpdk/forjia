#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.0,<3"]
# ///
"""Shape a land with rain, falls and waves, and write its heights, its maps and its GLB.

Usage:
  python shape_land.py LAND.json --out FOLDER [--seed N] [--cells 1024] [--mesh 512]
                       [--tiles 1] [--dry-run]

The land starts as a coarse table of heights and ages under the rain: rivers cut valleys that join,
hard rock stays as cliffs, loose earth gathers below and the sea eats the shore. The same
description and seed give the same land; each seed gives another one.

LAND.json has `size_m`, `shape`, `rock`, `water`, `ground` and `colours`; assets/lands/ has one of
each kind and references/shaping-land.md says what every value does.

FOLDER gets height.png (16-bit grey, for the terrain of an engine), cover.png (red rock, green
where plants grow, blue loose stones and sand), land.npz (every map, for place_plants.py), land.json
(metres of all of them) and land.glb, one for each tile. --cells is the side of the maps: 128, 256,
512, 1024 or 2048. --mesh is the squares on each side of the GLB; 0 writes none. --dry-run shapes a
small copy of 128 cells, reports it and writes nothing.
Prints one JSON line. Exit codes: 0 written, 2 bad input, 3 numpy missing.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print(json.dumps({"ok": False, "summary": "shape_land.py needs numpy.",
                      "next": "uv tool install --force 'forjia[mcp,images,land]', or run the "
                              "script with `uv run`"}))
    sys.exit(3)

import land_files
import land_maps
from land_noise import Noise, blur, first_shape, grid, ramp, twice
from land_water import Rivers, carve, flood, rain_drops, slide, waves

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HILLS = {"height_m": 40.0, "size_m": 400.0, "octaves": 5, "ridged": False, "sharp": 1.0,
         "between_m": None}
MESAS = {"height_m": 60.0, "size_m": 330.0, "share": 0.4, "softness": 0.12, "between_m": None}
SECTIONS = {
    "shape": {"sketch": [[0, 0], [0, 0]], "bend_m": 0.0, "bend_size_m": 260.0, "hills": [],
              "mesas": [], "starts": 0.7, "edge": 1.0},
    "rock": {"layer_m": 14.0, "contrast": 0.5, "tilt": 0.1, "stands": 1.2},
    "water": {"rain": 1.0, "age": 40.0, "power": 0.45, "carries": 0.05, "drops": 0.1, "lift": 1.0,
              "sea_m": None, "waves_m": 0.0},
    "ground": {"soil_slope": 0.65, "creep": 0.2, "dry": 0.0},
    "colours": {"rock": [0.15, 0.14, 0.125], "earth": [0.16, 0.12, 0.075],
                "green": [0.08, 0.12, 0.04], "loose": [0.22, 0.18, 0.125]},
}
LIMITS = {
    "size_m": (64, 16384), "bend_m": (0, 500), "bend_size_m": (10, 5000), "starts": (0, 1),
    "edge": (0, 2), "height_m": (-2000, 4000), "octaves": (1, 8), "sharp": (0.5, 4),
    "share": (0.02, 0.98), "softness": (0.01, 0.5), "layer_m": (1, 500), "contrast": (0, 4),
    "tilt": (-1, 1), "stands": (0.3, 4), "rain": (0, 10), "age": (0, 500), "power": (0.3, 0.6),
    "carries": (0, 1), "drops": (0, 1), "lift": (0, 4), "sea_m": (-2000, 4000),
    "waves_m": (0, 200), "soil_slope": (0.2, 1.5), "creep": (0, 2), "dry": (0, 1),
}
STEPS = (40, 24, 12, 5, 3)   # ages of rain at 1/8 of the cells, 1/4, 1/2 and all of them
MARGIN = 1 / 32   # made on each side and cut away: the border of the grid does not age well
SIDES = (128, 256, 512, 1024, 2048)
MOST_TRIANGLES = 2_000_000   # what ForjIA Engine takes in one model


class InputError(ValueError):
    pass


def number(value, name: str, low: float, high: float) -> float:
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not low <= value <= high:
        raise InputError(f"{name} must be a number from {low} to {high}")
    return float(value)


def table(value, name: str) -> list[list[float]]:
    good = (isinstance(value, list) and 2 <= len(value) <= 65
            and all(isinstance(row, list) and 2 <= len(row) <= 65 for row in value))
    if not good or len({len(row) for row in value}) != 1:
        raise InputError(f"{name} must be 2 to 65 rows of 2 to 65 heights, all rows as long")
    return [[number(part, name, -2000, 8000) for part in row] for row in value]


def filled(section, name: str, defaults: dict) -> dict:
    """The defaults with what the land says over them, checked."""
    if not isinstance(section, dict):
        raise InputError(f"{name} must be an object")
    unknown = sorted(set(section) - set(defaults))
    if unknown:
        raise InputError(f"{name} has no {', '.join(unknown)}; it has {', '.join(defaults)}")
    out = dict(defaults)
    for key, value in section.items():
        usual, full = defaults[key], f"{name}.{key}"
        if key == "sketch":
            value = table(value, full)
        elif key in ("hills", "mesas"):
            if not isinstance(value, list) or len(value) > 12:
                raise InputError(f"{full} must be a list of at most 12")
            parts = HILLS if key == "hills" else MESAS
            value = [filled(part, f"{full}[{k}]", parts) for k, part in enumerate(value)]
        elif key == "between_m":
            if not isinstance(value, list) or len(value) != 2:
                raise InputError(f"{full} must be [height with none, height with all]")
            value = [number(part, full, -2000, 8000) for part in value]
            if value[0] == value[1]:
                raise InputError(f"{full} must be two different heights")
        elif isinstance(usual, bool):
            if not isinstance(value, bool):
                raise InputError(f"{full} must be true or false")
        elif isinstance(usual, list):
            if not isinstance(value, list) or len(value) != 3:
                raise InputError(f"{full} must be three numbers from 0 to 1")
            value = [number(part, full, 0, 1) for part in value]
        elif value is not None or usual is not None:
            low, high = (10, 5000) if key == "size_m" else LIMITS[key]
            value = number(value, full, low, high)
            value = int(value) if key == "octaves" else value
        out[key] = value
    return out


def read_land(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path} must be a JSON object")
    known = {"about", "size_m", *SECTIONS}
    if set(data) - known:
        raise InputError(f"a land has only {', '.join(sorted(known))}")
    land = {name: filled(data.get(name, {}), name, usual) for name, usual in SECTIONS.items()}
    land["size_m"] = number(data.get("size_m", 1024), "size_m", *LIMITS["size_m"])
    if land["water"]["waves_m"] and land["water"]["sea_m"] is None:
        raise InputError("water.waves_m needs water.sea_m, the height of the sea")
    return land


def ease_of(height, x, z, rock: dict, noise: Noise):
    """How easily water digs each cell, by the layer of rock that shows there: 1 is common rock."""
    if not rock["contrast"]:
        return np.ones_like(height)
    wavy = 4 * (noise.one(x / 90 + 5, z / 90 + 8) - 0.5) * min(rock["layer_m"] / 12, 1.5)
    layer = (height + rock["tilt"] * (0.7 * x + 0.4 * z) + wavy) / rock["layer_m"]
    hard = (0.65 * noise.one(layer, 0 * layer + 0.5)
            + 0.35 * noise.one(layer * 2.7 + 40, 0 * layer + 3.5))
    return np.exp(-rock["contrast"] * (2 * ramp(0.35, 0.62, hard) - 1))


def shaped(land: dict, cells: int, seed: int):
    """Age the land from a small grid to the whole one. Gives the height, the soil and more."""
    shape, rock = land["shape"], land["rock"]
    size = land["size_m"] * (1 + 2 * MARGIN)
    water, ground = land["water"], land["ground"]
    noise, rng = Noise(seed), np.random.default_rng(seed)
    sea = -1e9 if water["sea_m"] is None else water["sea_m"]
    sides = [round(side * (1 + 2 * MARGIN)) for side in (cells // 8, cells // 4, cells // 2, cells)
             if side >= 128]
    height = soil = None

    for level, side in enumerate(sides):
        cell = size / side
        x, z = grid(side, size)
        first = first_shape(shape, noise, size, x, z)
        if level == 0:
            low = max(sea, float(first.min()))
            height = np.where(first > sea, low + (first - low) * shape["starts"], first)
            soil = np.zeros_like(height)
        else:   # the bigger grid brings the small shapes that did not fit in the last one
            height = twice(height) + (first - blur(first, 2)) * 0.5
            soil = np.maximum(twice(soil), 0)
        height += (noise.layers(x / cell / 3.1 + 9, z / cell / 3.1, 2) - 0.5) * cell * 0.25
        rim = np.zeros(height.shape, bool)
        rim[[0, -1]] = rim[:, [0, -1]] = True
        kept = np.where(first > sea, low + (first - low) * shape["edge"], first)[rim]
        share = (1.0 if level == 0 else 0.12) / STEPS[level]
        rises = water["lift"] * np.maximum(first - low, 0) * share * (first > sea)
        for _ in range(STEPS[level]):
            height += rises
            height[rim] = kept
            rivers = Rivers(flood(height, sea, 1e-4 * cell, rng), sea, rng)
            ease = ease_of(height, x, z, rock, noise)
            wear = 0.06 * water["rain"] * water["age"] * share * ease
            height, soil = carve(height, soil, rivers, wear, cell, sea, water)
            stands = rock["stands"] * np.clip(ease ** -0.5, 0.5, 3.5)
            slide(height, soil, stands, ground["soil_slope"], cell, 4,
                  min(4 * ground["creep"] / cell**2, 0.2))
    ease = ease_of(height, x, z, rock, noise)
    stands = rock["stands"] * np.clip(ease ** -0.5, 0.5, 3.5)
    rain_drops(height, soil, np.clip(ease, 0.05, 3), cell, sea,
               int(water["drops"] * height.size), rng)
    slide(height, soil, stands, ground["soil_slope"], cell, 10, 0.03)
    if water["waves_m"]:
        waves(height, soil, ease, cell, sea, water["waves_m"], noise)
        slide(height, soil, 2.6 * np.clip(ease ** -0.5, 0.6, 2), ground["soil_slope"], cell, 6, 0)
    kept = (slice(round(cells * MARGIN), -round(cells * MARGIN)),) * 2
    height, soil, x, z = (values[kept].copy() for values in (height, soil, x, z))
    return land_maps.make(height, soil, cell, sea, land, noise, x, z, rng)


def painted(maps: dict, colours: dict):
    """The colour of each cell by what covers it, for a first look without textures."""
    out = np.array(colours["earth"]) * np.ones((*maps["height"].shape, 3))
    for name in ("green", "loose", "rock"):
        out += maps[name][..., None] * (np.array(colours[name]) - out)
    return out * (0.7 + 0.3 * np.clip(maps["sun"], 0, 1))[..., None]


def write(folder: Path, maps: dict, land: dict, args) -> tuple[dict, list[dict]]:
    folder.mkdir(parents=True, exist_ok=True)
    height = maps["height"]
    low, high = float(height.min()), float(height.max())
    grey = ((height - low) / max(high - low, 1e-6) * 65535).round().astype(np.uint16)
    (folder / "height.png").write_bytes(land_files.png(grey))
    cover = np.stack([maps["rock"], maps["green"], maps["loose"]], 2)
    (folder / "cover.png").write_bytes(land_files.png((cover * 255).round().astype(np.uint8)))
    np.savez_compressed(folder / "land.npz", size_m=np.float32(land["size_m"]),
                        **{name: values.astype(np.float32) for name, values in maps.items()})
    tiles = []
    if args.mesh:
        for k, (about, mesh) in enumerate(land_files.surface(
                height, painted(maps, land["colours"]), land["size_m"], args.mesh, args.tiles)):
            path = folder / (f"land-{k + 1}.glb" if args.tiles > 1 else "land.glb")
            data = land_files.glb(path.stem, mesh)
            path.write_bytes(data)
            tiles.append({"file": path.name, **about, "mb": round(len(data) / 1e6, 2)})
    about = {"size_m": land["size_m"], "low_m": round(low, 3), "high_m": round(high, 3),
             "cells": args.cells, "seed": args.seed, "sea_m": land["water"]["sea_m"],
             "tiles": tiles}
    (folder / "land.json").write_text(json.dumps(about, indent=1) + "\n", encoding="utf-8")
    return about, tiles


def warnings_of(maps: dict, land: dict, args) -> list[str]:
    said, height = [], maps["height"]
    cell = land["size_m"] / args.cells
    if cell > 4:
        said.append(f"each cell is {cell:g} m: too coarse to walk on; raise --cells or lower "
                    "size_m")
    if np.ptp(height) / 65535 > 0.05:
        said.append("height.png has steps over 5 cm: smooth it after importing")
    if not args.dry_run and args.mesh and args.mesh < args.cells / 2:
        said.append("the GLB has less than half of the detail of the maps; raise --mesh")
    return said


def answer(ok: bool, summary: str, data=None, warnings=(), following=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data or {},
                      "warnings": list(warnings), "next": following}))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("land", help="JSON with the description")
    parser.add_argument("--out", required=True, help="folder to write")
    parser.add_argument("--seed", type=int, default=1, help="another number, another land")
    parser.add_argument("--cells", type=int, default=1024, choices=SIDES)
    parser.add_argument("--mesh", type=int, default=512, help="squares on each side of the GLB")
    parser.add_argument("--tiles", type=int, default=1, help="GLB files on each side")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    start = time.monotonic()
    try:
        if args.seed < 0:
            raise InputError("--seed must be 0 or more")
        if args.mesh and not 8 <= args.mesh <= 4096:
            raise InputError("--mesh must be 0 or from 8 to 4096")
        if not 1 <= args.tiles <= 16:
            raise InputError("--tiles must be from 1 to 16")
        if 2 * (args.mesh / args.tiles) ** 2 > MOST_TRIANGLES:
            raise InputError(f"each GLB would pass {MOST_TRIANGLES:,} triangles: raise --tiles")
        land = read_land(Path(args.land))
        if args.dry_run:
            args.cells = 128
        maps = shaped(land, args.cells, args.seed)
        height = maps["height"]
        about = {"low_m": round(float(height.min()), 1), "high_m": round(float(height.max()), 1),
                 "rock_share": round(float(maps["rock"].mean()), 3),
                 "steep_share": round(float((maps["slope"] > 1).mean()), 3),
                 "sea_share": 0.0 if "shore" not in maps
                 else round(float((height <= land["water"]["sea_m"]).mean()), 3)}
        if not args.dry_run:
            about |= write(Path(args.out), maps, land, args)[0]
    except (InputError, OSError) as exc:
        return answer(False, str(exc))
    about["seconds"] = round(time.monotonic() - start, 1)
    return answer(True, f"{'Tried' if args.dry_run else 'Wrote'} a land of {land['size_m']:g} m "
                        f"from {about['low_m']:g} to {about['high_m']:g} m high.",
                  about, warnings_of(maps, land, args),
                  "look at it in the engine from the eyes of the player and from the highest "
                  "point; then place_plants.py of vegetation-foliage")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
