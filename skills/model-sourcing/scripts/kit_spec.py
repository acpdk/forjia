"""The JSON spec of a kit model: its fields, its shapes and where each copy goes."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

import model_blend
import model_clips
import model_shapes as shapes
from model_math import InputError, add, cross, dot, mul, norm, sub

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes"
SPEC_KEYS = {"name", "about", "height", "palette", "base", "rig", "joints", "parts", "clips",
             "shading", "finish", "materials"}
MAX_COPIES = 64
TEXTURES = (128, 256, 512, 1024)  # pixels per side
FINISHES = {"stylised": 20000, "realistic": 80000}  # triangle limit of a hero, common practice


def read_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the spec {path}: {exc}") from exc
    if not isinstance(spec, dict) or not (spec.get("parts") or spec.get("base")):
        raise InputError(f"{path}: a spec is an object with 'parts' (or a 'base')")
    unknown = sorted(set(spec) - SPEC_KEYS)
    if unknown:
        raise InputError(f"{path}: unknown keys {', '.join(unknown)}")
    return spec


def recipe_path(name: str, near: Path | None = None) -> Path:
    if near and name.endswith(".json"):
        return near / name
    path = RECIPES / f"{name}.json"
    if not re.fullmatch(r"[a-z0-9-]+", name) or not path.is_file():
        raise InputError(f"no recipe {name!r}; run 'model_kit.py list'")
    return path


def vector(value, what: str, size: int = 3) -> tuple:
    if not isinstance(value, (list, tuple)) or len(value) != size or not all(
            isinstance(v, (int, float)) and math.isfinite(v) for v in value):
        raise InputError(f"{what} must be {size} numbers")
    return tuple(float(v) for v in value)


def number(part: dict, key: str, default=None) -> float:
    value = part.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{part.get('shape', 'spec')}: '{key}' must be a number")
    return float(value)


def turned(point, degrees):
    return model_clips.turn(model_clips.quat(degrees), point)


def swap_side(joint):
    if isinstance(joint, str) and joint.endswith(("_L", "_R")):
        return joint[:-1] + ("R" if joint.endswith("L") else "L")
    return joint


def make_shape(part: dict):
    """(shape, colour index per triangle or None) in the part's own space."""
    kind = part["shape"]
    if kind == "tube":
        path, joints = part.get("path"), part.get("joints")
        if not isinstance(path, list):
            raise InputError("tube: 'path' must be a list of [x, y, z, radius]")
        rings = []
        for row in path:
            row = vector(row, "tube path point", 5 if len(row) == 5 else 4)
            rings.append((row[:3], row[3], row[-1]))
        if joints and len(joints) != len(rings):
            raise InputError("tube: 'joints' needs one joint per path point")
        weights = [[(j, 1.0)] for j in joints] if joints else None
        return shapes.tube(rings, int(number(part, "sides", 8)), part.get("caps", "round"),
                           weights, number(part, "spin", 0)), None
    if kind == "lathe":
        profile = [vector(p, "lathe profile point", 2) for p in part.get("profile", [])]
        return shapes.lathe(profile, int(number(part, "sides", 10))), None
    if kind == "box":
        bevel = number(part, "bevel") if "bevel" in part else None
        return shapes.box(vector(part.get("size"), "box size"), bevel,
                          vector(part.get("taper", [1, 1]), "box taper", 2)), None
    if kind == "extrude":
        points = [vector(p, "extrude point", 2) for p in part.get("points", [])]
        return shapes.extrude(points, number(part, "depth"), number(part, "bevel", 0)), None
    if kind == "blob":
        return shapes.blob(vector(part.get("radii"), "blob radii"), int(number(part, "detail", 2)),
                           number(part, "rough", 0), int(number(part, "seed", 1))), None
    if kind == "leaves":
        return shapes.leaves(vector(part.get("radii"), "leaves radii"), number(part, "count", 200),
                             vector(part.get("leaf", [0.12, 0.06]), "leaf", 2),
                             number(part, "hollow", 0.55), int(number(part, "seed", 1))), None
    if kind == "torus":
        return shapes.torus(number(part, "radius"), number(part, "thickness"),
                            int(number(part, "sides", 14)), int(number(part, "tube_sides", 6)),
                            number(part, "arc", 360)), None
    items = []
    for item in part.get("items", []):
        items += blend_item(item, part)
    if not items:
        raise InputError("blend: 'items' is empty")
    smooth = number(part, "smooth", 0.05)
    shape, owners = model_blend.blend(items, smooth, int(number(part, "detail", 26)))
    return shape, [items[i]["colour"] for i in owners]


def blend_item(item: dict, part: dict) -> list[dict]:
    """A blend item (ball, limb or block) checked, and its mirrored twin."""
    known = {"ball", "limb", "block", "at", "joint", "colour", "cut", "mirror", "round", "note"}
    kinds = [k for k in ("ball", "limb", "block") if k in item]
    if len(kinds) != 1 or set(item) - known:
        raise InputError("blend: an item is one of ball, limb or block, with at, joint, colour, "
                         "cut, mirror, round")
    kind, value = kinds[0], item[kinds[0]]
    out = {"kind": kind, "joint": item.get("joint", part.get("joint")),
           "colour": item.get("colour", part.get("colour", "main")), "cut": item.get("cut", False)}
    if kind == "limb":
        rows = [vector(p, "limb point", 4) for p in value]
        if len(rows) < 2:
            raise InputError("blend: a limb needs two or more [x, y, z, radius] points")
        out["path"] = [(r[:3], r[3]) for r in rows]
    else:
        out["at"] = vector(item.get("at", [0, 0, 0]), "item at")
        out["radii" if kind == "ball" else "size"] = \
            (float(value),) * 3 if isinstance(value, (int, float)) else vector(value, kind)
        out["round"] = float(item.get("round", 0.02))
    if not item.get("mirror"):
        return [out]
    twin = {**out, "joint": swap_side(out["joint"])}
    if kind == "limb":
        twin["path"] = [((-p[0], p[1], p[2]), r) for p, r in out["path"]]
    else:
        twin["at"] = (-out["at"][0], *out["at"][1:])
    return [out, twin]


def placements(part: dict) -> list:
    """Point functions, one per copy, from scale, rot, ring, repeat, at (in that order)."""
    scale = part.get("scale", 1)
    scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else vector(scale, "scale")
    if 0 in scale:
        raise InputError("scale must not be 0")
    rot, at = vector(part.get("rot", [0, 0, 0]), "rot"), vector(part.get("at", [0, 0, 0]), "at")
    ring, repeat = part.get("ring", {}), part.get("repeat", {})
    around, row = int(ring.get("count", 1)), int(repeat.get("count", 1))
    if around < 1 or row < 1 or around * row > MAX_COPIES:
        raise InputError(f"ring and repeat make 1 to {MAX_COPIES} copies")
    axis = "xyz".find(ring.get("axis", "y"))
    if axis < 0:
        raise InputError("ring axis must be x, y or z")
    radius, arc = float(ring.get("radius", 0)), float(ring.get("arc", 360))
    out_dir = (0.0, 0.0, 1.0) if axis != 2 else (0.0, 1.0, 0.0)
    step = vector(repeat.get("step", [0, 0, 0]), "repeat step")
    twist = vector(repeat.get("turn", [0, 0, 0]), "repeat turn")
    grow = float(repeat.get("scale", 1))
    made = []
    for i in range(around):
        angle = arc * i / (around if arc >= 360 else max(1, around - 1)) + float(
            ring.get("start", 0))
        spin = tuple(angle if a == axis else 0.0 for a in range(3))
        for k in range(row):
            def place(p, spin=spin, k=k):
                p = tuple(a * b * grow ** k for a, b in zip(p, scale))
                p = turned(p, add(rot, mul(twist, k)))
                p = turned(add(p, mul(out_dir, radius)), spin)
                return add(add(p, mul(step, k)), at)
            made.append(place)
    return made


def painted(part: dict, points, colour: str) -> str:
    """The colour of a triangle after the part's paint rules (world space, last match wins)."""
    middle = mul(add(add(points[0], points[1]), points[2]), 1 / 3)
    for rule in part.get("paint", []):
        if set(rule) - {"axis", "above", "below", "near", "radius", "facing", "colour"}:
            raise InputError("paint: a rule has axis, above, below, near, radius, facing, colour")
        value = middle["xyz".index(rule.get("axis", "y"))]
        if value < rule.get("above", -1e9) or value > rule.get("below", 1e9):
            continue
        if "near" in rule and math.dist(middle, rule["near"]) > rule.get("radius", 0.1):
            continue
        if "facing" in rule:
            normal = norm(cross(sub(points[1], points[0]), sub(points[2], points[0])))
            if dot(normal, norm(vector(rule["facing"], "facing"))) < 0.5:
                continue
        colour = rule.get("colour", colour)
    return colour


def finish_of(spec: dict, args) -> str:
    finish = getattr(args, "finish", None) or spec.get("finish", "stylised")
    if finish not in FINISHES:
        raise InputError(f"finish must be one of {', '.join(FINISHES)}")
    return finish
