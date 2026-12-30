#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.0,<3"]
# ///
"""Place plants where each kind would live, by water, shade, slope and height.

Usage:
  python place_plants.py PLANTS.json --land FOLDER --out plants.json [--seed N] [--years 256]
                         [--area X0,Z0,X1,Z1] [--most 8000] [--dry-run]

Seeds fall, plants grow, the tall ones shade the small ones and those in a bad place die, so woods
get dense by the water, thin on dry slopes, and have young plants at their edge.

--land is the folder that shape_land.py of terrain-systems wrote. PLANTS.json has `species`, a list;
assets/plants/ has one for each kind of land and references/placing-plants.md says what each value
does. `height_m` and `crown_radius_m` are the ones that grow_tree.py answers.
--area limits the place, in metres with the origin in the middle. --most keeps the biggest plants.
Each plant of the file has `species`, `place` [x, y, z] in metres with y on the ground, `turn` in
degrees, `scale` of the model, `health` from 0 to 1 and `model` if the species has `models`.
Prints one JSON line. Exit codes: 0 written, 2 bad input, 3 numpy missing.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
import zipfile
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print(json.dumps({"ok": False, "summary": "place_plants.py needs numpy.",
                      "next": "uv tool install --force 'forjia[mcp,images,land]', or run the "
                              "script with `uv run`"}))
    sys.exit(3)

import plant_life

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NEEDED = ("height_m", "crown_radius_m")
SPECIES = {   # usual value, lowest, highest
    "height_m": (None, 0.05, 100), "crown_radius_m": (None, 0.05, 30), "water": (0.5, 0, 1),
    "water_range": (0.25, 0.02, 2), "shade": (0.3, 0, 1), "steepest": (0.8, 0.05, 3),
    "on_rock": (0.07, 0, 1), "on_loose": (0.6, 0, 1), "highest_m": (None, -2000, 8000),
    "shore_m": (0, 0, 80), "grown_years": (None, 1, 500), "lives_years": (None, 5, 2000),
    "seeds_m": (None, 1, 500), "vary": (0.15, 0, 0.6), "lean": (2, 0, 30),
}
MAPS = ("height", "slope", "sun", "wet", "stream", "rock", "loose")


class InputError(ValueError):
    pass


def number(value, name: str, low: float, high: float) -> float:
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not low <= value <= high:
        raise InputError(f"{name} must be a number from {low} to {high}")
    return float(value)


def read_species(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict) or set(data) - {"about", "species"}:
        raise InputError(f"{path} must be an object with `species` and, if wanted, `about`")
    kinds = data.get("species")
    if not isinstance(kinds, list) or not 1 <= len(kinds) <= 24:
        raise InputError("species must be a list of 1 to 24")
    out = [one_species(kind, k) for k, kind in enumerate(kinds)]
    if len({kind["name"] for kind in out}) != len(out):
        raise InputError("two species have the same name")
    return out


def one_species(kind, k: int) -> dict:
    name = kind.get("name") if isinstance(kind, dict) else None
    if not isinstance(name, str) or not name:
        raise InputError(f"species[{k}] must be an object with a name")
    known = {"name", "models", *SPECIES}
    if set(kind) - known:
        raise InputError(f"{name} has no {', '.join(sorted(set(kind) - known))}; a species has "
                         f"{', '.join(['name', 'models', *SPECIES])}")
    missing = [key for key in NEEDED if key not in kind]
    if missing:
        raise InputError(f"{name} needs {' and '.join(missing)}")
    out = {"name": name, "models": kind.get("models", [])}
    if not isinstance(out["models"], list) or not all(isinstance(m, str) for m in out["models"]):
        raise InputError(f"{name}.models must be a list of files")
    for key, (usual, low, high) in SPECIES.items():
        value = kind.get(key)
        out[key] = usual if value is None else number(value, f"{name}.{key}", low, high)
    tall = out["height_m"]   # what a plant of that size does when the species does not say
    out["grown_years"] = out["grown_years"] or 5 + 4 * tall
    out["lives_years"] = out["lives_years"] or 40 + 12 * tall
    out["seeds_m"] = out["seeds_m"] or 12 + 1.5 * tall
    return out


def read_maps(folder: Path) -> tuple[dict, float]:
    path = folder / "land.npz"
    try:
        with np.load(path, allow_pickle=False) as data:
            maps = {name: data[name].astype(float) for name in (*MAPS, "size_m")}
            maps["shore"] = data["shore"].astype(float) if "shore" in data else None
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise InputError(f"cannot read {path}, which shape_land.py writes: {exc}") from exc
    return maps, float(maps.pop("size_m"))


def read_area(text: str | None, size: float) -> tuple[float, float, float, float]:
    half = size / 2
    if text is None:
        return -half, -half, half, half
    try:
        x0, z0, x1, z1 = (float(part) for part in text.split(","))
    except ValueError:
        raise InputError("--area must be four numbers: X0,Z0,X1,Z1") from None
    area = max(x0, -half), max(z0, -half), min(x1, half), min(z1, half)
    if area[2] - area[0] < 1 or area[3] - area[1] < 1:
        raise InputError(f"--area must cover some of the land, from {-half:g} to {half:g} m")
    return area


def listed(plants: dict, kinds: list[dict], maps: dict, size: float, most: int, rng):
    """The plants as they go to the file, the biggest ones when there are too many."""
    tall = np.array([kind["height_m"] for kind in kinds])[plants["kind"]] * plants["grown"]
    keep = np.argsort(-tall, kind="stable")[:most]
    x, z, kind, grown, health = (plants[key][keep]
                                 for key in ("x", "z", "kind", "grown", "health"))
    ground = plant_life.between(maps["height"], x, z, size)
    vary = np.array([one["vary"] for one in kinds])[kind]
    lean = np.array([one["lean"] for one in kinds])[kind]
    scale = np.maximum(grown, 0.08) * (1 + vary * rng.uniform(-1, 1, len(x)))
    turn, tilts = rng.uniform(0, 360, len(x)), rng.normal(size=len(x)) * lean / 2
    pick = rng.random(len(x))
    rows = []
    for k in range(len(x)):
        one = kinds[kind[k]]
        row = {"species": one["name"],
               "place": [round(float(x[k]), 2), round(float(ground[k]), 2), round(float(z[k]), 2)],
               "turn": round(float(turn[k]), 1), "lean": round(float(tilts[k]), 1),
               "scale": round(float(scale[k]), 3), "health": round(float(health[k]), 2)}
        if one["models"]:
            row["model"] = one["models"][int(pick[k] * len(one["models"]))]
        rows.append(row)
    return rows


def answer(ok: bool, summary: str, data=None, warnings=(), following=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data or {},
                      "warnings": list(warnings), "next": following}))
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plants", help="JSON with the species")
    parser.add_argument("--land", required=True, help="folder written by shape_land.py")
    parser.add_argument("--out", required=True, help="JSON to write")
    parser.add_argument("--seed", type=int, default=1, help="another number, other plants")
    parser.add_argument("--years", type=int, default=256, help="from 8 to 2000")
    parser.add_argument("--area", help="X0,Z0,X1,Z1 in metres; write --area=-50,... if negative")
    parser.add_argument("--most", type=int, default=8000, help="plants in the file")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    start = time.monotonic()
    try:
        if args.seed < 0 or args.most < 1 or not 8 <= args.years <= 2000:
            raise InputError("--seed must be 0 or more, --most 1 or more, --years from 8 to 2000")
        kinds = read_species(Path(args.plants))
        maps, size = read_maps(Path(args.land))
        area, rng = read_area(args.area, size), np.random.default_rng(args.seed)
        fit = plant_life.fits(kinds, maps, size / len(maps["height"]))
        plants, full = plant_life.live(kinds, fit, size, area, args.years, rng)
        rows = listed(plants, kinds, maps, size, args.most, rng)
        if not args.dry_run:
            out = Path(args.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text("[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]\n",
                           encoding="utf-8")
    except (InputError, OSError) as exc:
        return answer(False, str(exc))
    grown, said = len(plants["x"]), []
    alive = np.bincount(plants["kind"], minlength=len(kinds)).tolist()
    if grown > len(rows):
        said.append(f"{grown - len(rows)} smaller plants were left out by --most")
    if full:
        said.append(f"it stopped at {plant_life.MOST_PLANTS:,} plants: use --area, in parts")
    said += [f"no {kind['name']} lives here: change its water, steepest, highest_m or shore_m"
             for kind, count in zip(kinds, alive) if not count]
    return answer(True, f"{'Would write' if args.dry_run else 'Wrote'} {len(rows)} of {grown} "
                        f"plants after {args.years} years.",
                  {"file": args.out, "written": len(rows), "grown": grown,
                   "species": {kind["name"]: count for kind, count in zip(kinds, alive)},
                   "seconds": round(time.monotonic() - start, 1)},
                  said, "put them as instances, one batch for each model, and look from the eyes "
                        "of the player")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
