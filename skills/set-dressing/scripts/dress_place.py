#!/usr/bin/env python3
"""Dress a place from its story: put its things down in believable groups, and check the result.

  place  SPEC.json --out PLACED.json [--seed N]   a first layout: groups, stacks, things pushed
                                                  against walls, small things around big ones
  check  SPEC.json PLACED.json                    the rules, on that layout or on one exported
                                                  from the engine after hand edits
  map    SPEC.json PLACED.json --out MAP.svg      the plan seen from above

Spec: assets/dressing.json shows every field. Units are metres and degrees, Y up, and `yaw` turns
around Y as in three.js and Godot (Unity and Unreal: see references/engine-placement.md).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import traceback
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dressing_checks import TIERS, all_problems, blocks, overlap

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TRIES = 400
# How far a person's hand turns a thing from the line of its wall or group (common practice).
LOOSE_TURN = {"large": 4.0, "medium": 16.0, "small": 180.0}


class InputError(Exception):
    pass


def load(path: str) -> object:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"File not found: {path}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InputError(f"{path} is not valid JSON: {exc}") from exc


def numbers(value: object, count: int) -> bool:
    return (isinstance(value, list) and len(value) == count
            and all(isinstance(v, (int, float)) and math.isfinite(v) for v in value))


def points(value: object, least: int) -> bool:
    return isinstance(value, list) and len(value) >= least and all(numbers(v, 2) for v in value)


def read_spec(path: str) -> dict:
    spec = load(path)
    if not isinstance(spec, dict) or not isinstance(spec.get("groups"), list) or not spec["groups"]:
        raise InputError("the spec needs a list of 'groups'")
    if not points(spec.get("bounds"), 2):
        raise InputError("'bounds' must be [[min_x, min_z], [max_x, max_z]]")
    for wall in spec.get("walls", []):
        if not points(wall, 2):
            raise InputError("each wall is [[x, z], [x, z]]")
    for path_ in spec.get("paths", []):
        if not points(path_.get("points"), 2) or not path_.get("width") or not path_.get("id"):
            raise InputError("each path needs 'id', 'points' (two or more) and 'width'")
        reach = path_.get("reach", 1)
        if isinstance(reach, bool) or not isinstance(reach, (int, float)) or reach <= 0:
            raise InputError(f"path {path_['id']}: 'reach' must be metres above 0")
    for rest in spec.get("rest", []):
        if not numbers(rest.get("at"), 2) or "radius" not in rest:
            raise InputError("each rest area needs 'at' and 'radius'")
    for group in spec["groups"]:
        name = group.get("id")
        if not name or not numbers(group.get("at"), 2) or not group.get("items"):
            raise InputError(f"group {name!r} needs 'id', 'at' [x, z] and 'items'")
        for item in group["items"]:
            size = item.get("size")
            if (not item.get("model") or item.get("tier") not in TIERS or not numbers(size, 3)
                    or min(size) <= 0):
                raise InputError(f"group {name}: each item needs 'model', 'tier' "
                                 f"({', '.join(TIERS)}) and 'size' [width, height, "
                                 "depth] in metres")
    read_items(spec.get("fixed", []), "'fixed'")
    return spec


def read_items(items: object, where: str) -> list[dict]:
    if not isinstance(items, list):
        raise InputError(f"{where} needs a list of placements")
    for p in items:
        if (not isinstance(p, dict) or not p.get("id") or not p.get("model")
                or p.get("tier") not in TIERS or not numbers(p.get("pos"), 3)
                or not numbers(p.get("size"), 3) or not isinstance(p.get("yaw"), (int, float))):
            raise InputError(f"placement {p.get('id') if isinstance(p, dict) else p!r} needs id, "
                             "model, tier, pos [x, y, z], yaw and size [w, h, d]")
    return items


def read_placed(path: str) -> list[dict]:
    data = load(path)
    return read_items(data.get("placed") if isinstance(data, dict) else data, path)


def nearest_wall(walls: list, x: float, z: float) -> tuple[float, float, float, float, float]:
    """The closest point on a wall, the unit normal towards (x, z), and the distance."""
    best = None
    for (x0, z0), (x1, z1) in walls:
        length2 = (x1 - x0) ** 2 + (z1 - z0) ** 2 or 1e-9
        t = min(1, max(0, ((x - x0) * (x1 - x0) + (z - z0) * (z1 - z0)) / length2))
        px, pz = x0 + t * (x1 - x0), z0 + t * (z1 - z0)
        nx, nz = -(z1 - z0) / math.sqrt(length2), (x1 - x0) / math.sqrt(length2)
        if nx * (x - px) + nz * (z - pz) < 0:
            nx, nz = -nx, -nz
        gap = math.hypot(x - px, z - pz)
        if best is None or gap < best[4]:
            best = (px, pz, nx, nz, gap)
    if best is None:
        raise InputError("an item needs a wall ('against' or 'mount'), but there are no 'walls'")
    return best


def propose(spec: dict, group: dict, item: dict, done: list[dict], rng: random.Random) -> dict:
    """One guess at where a person would have left this thing."""
    (w, h, d), tier = item["size"], item["tier"]
    gx, gz = group["at"]
    radius = group.get("radius", 1.0)
    turn = item.get("turn", LOOSE_TURN[tier])
    p = {"size": [w, h, d], "tier": tier, "yaw": group.get("facing", 0) + rng.uniform(-turn, turn)}
    mates = [q for q in done if q["group"] == group["id"] and not q.get("wall")]
    if item.get("on"):
        hosts = [q for q in mates if q["model"] == item["on"]]
        if not hosts:
            raise InputError(f"group {group['id']}: {item['model']} rests on {item['on']!r}, which "
                             "is not placed before it")
        host = rng.choice(hosts)
        while above := [q for q in done if q.get("on") == host["id"] and tier != "small"]:
            host = above[0]
        a = math.radians(host["yaw"])
        u = rng.uniform(-1, 1) * max(0.02, (host["size"][0] - w) * 0.45)
        v = rng.uniform(-1, 1) * max(0.02, (host["size"][2] - d) * 0.45)
        p.update(on=host["id"], yaw=host["yaw"] + rng.uniform(-turn, turn),
                 pos=[host["pos"][0] + u * math.cos(a) + v * math.sin(a),
                      host["pos"][1] + host["size"][1],
                      host["pos"][2] - u * math.sin(a) + v * math.cos(a)])
        return p
    x, z = gx + rng.gauss(0, radius * 0.5), gz + rng.gauss(0, radius * 0.5)
    if item.get("against") or "mount" in item:
        px, pz, nx, nz, _ = nearest_wall(spec.get("walls", []), x, z)
        gap = 0.005 if "mount" in item else rng.uniform(0.01, 0.05)
        swing = 0 if "mount" in item else w / 2 * math.sin(math.radians(min(turn, 20)))
        reach = d / 2 + gap + swing
        face = math.degrees(math.atan2(nx, nz))  # the front (+Z) looks away from the wall
        p.update(pos=[px + nx * reach, item.get("mount", 0.0), pz + nz * reach],
                 yaw=face + (0 if "mount" in item else rng.uniform(-turn, turn)))
        if "mount" in item:
            p["wall"] = True
    elif mates and rng.random() < 0.75:
        # Things gather around things: small ones at the foot of big ones.
        q = rng.choice(sorted(mates, key=lambda m: TIERS.index(m["tier"]))[:4])
        angle = rng.uniform(0, 2 * math.pi)
        reach = (max(q["size"][0], q["size"][2]) + max(w, d)) / 2 + abs(rng.gauss(0, 0.12))
        p["pos"] = [q["pos"][0] + math.cos(angle) * reach, 0.0,
                    q["pos"][2] + math.sin(angle) * reach]
    else:
        p["pos"] = [x, 0.0, z]
    return p


def fits(spec: dict, p: dict, done: list[dict]) -> bool:
    (x0, z0), (x1, z1) = spec["bounds"]
    x, _, z = p["pos"]
    half = min(p["size"][0], p["size"][2]) / 2
    if not (x0 + half <= x <= x1 - half and z0 + half <= z <= z1 - half):
        return False
    if any(q["id"] != p.get("on") and overlap(p, q) for q in done):
        return False
    return not any(blocks({**p, "solid": True}, path) for path in spec.get("paths", []))


def place(spec: dict, seed: int) -> tuple[list[dict], list[str]]:
    rng = random.Random(seed)
    # What the level already holds stays where it is, and everything else keeps clear of it.
    done: list[dict] = [{"group": "fixed", **p} for p in spec.get("fixed", [])]
    problems: list[str] = []
    used: dict[str, int] = {}
    for group in spec["groups"]:
        # Hosts first, then what rests on them; large before small inside each.
        order = sorted(group["items"], key=lambda i: (bool(i.get("on")), TIERS.index(i["tier"])))
        for item in order:
            for _ in range(item.get("count", 1)):
                number = used[item["model"]] = used.get(item["model"], 0) + 1
                name = f"{group['id']}/{item['model']}-{number}"
                for _ in range(TRIES):
                    p = propose(spec, group, item, done, rng)
                    if fits(spec, p, done):
                        break
                else:
                    problems.append(f"no room for {name} within {group.get('radius', 1.0)} m of "
                                    "its group: use fewer things, a bigger radius or another spot")
                    continue
                p.update(id=name, group=group["id"], model=item["model"],
                         variant=(number - 1) % max(1, item.get("variants", 1)),
                         pos=[round(v, 3) for v in p["pos"]], yaw=round(p["yaw"] % 360, 1))
                for key in ("aligned", "solid"):
                    if key in item:
                        p[key] = item[key]
                done.append(p)
    return done, problems


def draw_map(spec: dict, items: list[dict]) -> str:
    (x0, z0), (x1, z1) = spec["bounds"]
    scale = 900 / max(x1 - x0, z1 - z0)
    colours = {"large": "#3f5a73", "medium": "#c98a3b", "small": "#9c3f36"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {(x1 - x0) * scale:.0f} '
           f'{(z1 - z0) * scale:.0f}" font-family="sans-serif" font-size="11">',
           '<rect width="100%" height="100%" fill="#f3efe6"/>']

    def at(x: float, z: float) -> str:
        return f"{(x - x0) * scale:.1f},{(z - z0) * scale:.1f}"

    for path in spec.get("paths", []):
        line = " ".join(at(*p) for p in path["points"])
        out.append(f'<polyline points="{line}" fill="none" stroke="#dcd3c0" '
                   f'stroke-width="{path["width"] * scale:.1f}"/>')
    for a, b in spec.get("walls", []):
        out.append(f'<polyline points="{at(*a)} {at(*b)}" stroke="#222" stroke-width="4"/>')
    for p in sorted(items, key=lambda p: p["pos"][1]):
        x, _, z = p["pos"]
        cx, cy = at(x, z).split(",")
        w, d = p["size"][0] * scale, p["size"][2] * scale
        out.append(f'<rect x="{-w / 2:.1f}" y="{-d / 2:.1f}" width="{w:.1f}" height="{d:.1f}" '
                   f'transform="translate({cx} {cy}) rotate({-p["yaw"]})" '
                   f'fill="{colours[p["tier"]]}" fill-opacity="0.8">'
                   f'<title>{escape(p["id"])}</title></rect>')
    for group in spec["groups"]:
        cx, cy = at(*group["at"]).split(",")
        out.append(f'<text x="{cx}" y="{cy}" text-anchor="middle">{escape(group["id"])}</text>')
    return "\n".join([*out, "</svg>"])


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
        return code
    print(("PASS " if ok else "FAIL ") + summary)
    for key, value in data.items():
        if key != "problems":
            print(f"  {key}: {value}")
    for line in data.get("problems", []):
        print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("place", "check", "map"):
        p = sub.add_parser(name)
        p.add_argument("spec")
        if name != "place":
            p.add_argument("placed")
        if name != "check":
            p.add_argument("--out", required=True)
        if name == "place":
            p.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)
    try:
        spec = read_spec(args.spec)
        if args.command == "map":
            Path(args.out).write_text(draw_map(spec, read_placed(args.placed)), encoding="utf-8")
            return emit(args.json, True, f"Plan drawn in {args.out}.", {}, 0)
        if args.command == "place":
            items, problems = place(spec, args.seed)
            text = json.dumps({"place": spec.get("place"), "seed": args.seed, "placed": items},
                              indent=1)
            Path(args.out).write_text(text + "\n", encoding="utf-8")
            summary = f"{len(items)} things placed in {args.out}."
        else:
            items, problems = read_placed(args.placed), []
            summary = f"{len(items)} things checked."
        found, data = all_problems(spec, items)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    problems += found
    return emit(args.json, not problems, summary, {**data, "problems": problems},
                1 if problems else 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
