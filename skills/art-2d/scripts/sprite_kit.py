#!/usr/bin/env python3
"""Make animated pixel-art characters, creatures and icons from a JSON list of parts and bones.

  python sprite_kit.py list                                   neutral bases, shapes and rigs
  python sprite_kit.py recipe biped --out art-source/hero.kit.json
  python sprite_kit.py build art-source/hero.kit.json --out art/sprites/hero \
      --palette docs/style-bible.md --preview hero-preview.png
  python sprite_kit.py build art-source/hero.kit.json --out art/sprites/hero --grid hero.json

Parts are drawn as shaded shapes (light from one side, hue-shifted colour ramps, a coloured
outline) at the sprite's real pixel size, on bones that the clips of a rig move, so every frame
keeps the same colours, size and pivot. build writes one PNG per frame, a sheet with its JSON
(frame rectangles, clips with frame numbers, speed and loop, the pivot) and, with --grid, the
frames as a pixel_sprite.py spec: text grids to retouch by hand, pixel by pixel.

Start from the base of the rig, draw the game's own design in place of its grey masses, build,
look at --preview, repeat. The spec format is in references/sprite-kit-spec.md.
Prints one JSON object. --dry-run writes nothing. Exit codes: 0 ok, 1 a check failed (nothing
written), 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import itertools
import json
import math
import os
import re
import sys
import traceback
from pathlib import Path

import pixel_sprite
import sprite_clips
import sprite_styles
from sprite_sheet import HEX, LEVELS, InputError, nearest, ramp, read_allowed, save, sheet_files

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes"
SHAPES = {"ellipse": {"at", "r"}, "limb": {"path"}, "poly": {"points", "bevel"},
          "pixels": {"at", "rows"}}
COMMON = {"shape", "note", "bone", "colour", "z", "group", "shade", "flat", "rot", "only", "dither"}
SPEC_KEYS = {"name", "about", "size", "pivot", "light", "outline", "palette", "rig", "bones",
             "parts", "clips", "fps", "style", "accent"}
OUTLINE = 0           # the shade an outline takes from the colour it borders
MAX_SIDE = 256
MAX_AREA = 60_000_000  # pixels of all frames of a smooth sprite
MAX_COLOURS = 32      # common practice for a cohesive sprite
KEY_CHARS = ("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
             "!$%&()*+,-/:;<=>?@[]^_{|}~")
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
FEET = re.compile(r"foot|shin|leg|.*_lower")


# ---------------------------------------------------------------- reading the spec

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


# ---------------------------------------------------------------- posing

class Pose:
    """Where each bone stands in one frame. Spec units are pixels, Y up, pivot at 0, 0."""

    def __init__(self, bones: dict, frame: dict) -> None:
        self.at: dict[str | None, tuple] = {None: ((0.0, 0.0), 0.0, (1.0, 1.0), (0.0, 0.0))}
        for name, bone in bones.items():
            joint, parent = bone["at"], bone.get("parent")
            here, turn, scale, rest = self.at[parent]
            local = ((joint[0] - rest[0]) * scale[0], (joint[1] - rest[1]) * scale[1])
            x, y = rotate(local, turn)
            shift = frame["move"].get(name, (0, 0))
            size = frame["scale"].get(name, (1, 1))
            self.at[name] = ((here[0] + x + shift[0], here[1] + y + shift[1]),
                             turn + frame["rot"].get(name, 0.0),
                             (scale[0] * size[0], scale[1] * size[1]), tuple(joint))

    def world(self, bone, point) -> tuple[float, float]:
        here, turn, scale, rest = self.at[bone]
        x, y = rotate(((point[0] - rest[0]) * scale[0], (point[1] - rest[1]) * scale[1]), turn)
        return here[0] + x, here[1] + y

    def turn(self, bone) -> float:
        return self.at[bone][1]

    def scale(self, bone) -> tuple[float, float]:
        return self.at[bone][2]


def rotate(point, degrees: float) -> tuple[float, float]:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return point[0] * c - point[1] * s, point[0] * s + point[1] * c


def read_bones(spec: dict) -> dict:
    out: dict[str, dict] = {}
    for name, value in spec.get("bones", {}).items():
        value = value if isinstance(value, dict) else {"at": value}
        if value.get("parent") is not None and value["parent"] not in out:
            raise InputError(f"bone {name}: its parent must be listed first")
        out[name] = {"at": tuple(numbers(value.get("at"), f"bone {name}", 2)),
                     "parent": value.get("parent")}
    return out


# ---------------------------------------------------------------- drawing one frame

def cover(part: dict, pose: Pose):
    """(bounds, test) of a posed part; test(x, y) gives the surface normal there or None."""
    bone, kind = part.get("bone"), part["shape"]
    if kind == "ellipse":
        cx, cy = pose.world(bone, part["at"])
        sx, sy = pose.scale(bone)
        rx, ry = part["r"][0] * sx, part["r"][1] * sy
        angle = pose.turn(bone) + part.get("rot", 0)
        reach = max(rx, ry)

        def ellipse(x, y):
            u, v = rotate((x - cx, y - cy), -angle)
            u, v = u / rx, v / ry
            d = u * u + v * v
            return (*rotate((u, v), angle), math.sqrt(1 - d)) if d <= 1 else None
        return (cx - reach, cy - reach, cx + reach, cy + reach), ellipse
    if kind == "limb":
        sx = sum(pose.scale(bone)) / 2
        points = [(*pose.world(bone, p[:2]), p[2] * sx) for p in part["path"]]

        def limb(x, y):
            best = None
            for (ax, ay, ar), (bx, by, br) in itertools.pairwise(points):
                dx, dy = bx - ax, by - ay
                t = ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0)
                t = min(1.0, max(0.0, t))
                r = ar + (br - ar) * t
                u, v = (x - ax - dx * t) / r, (y - ay - dy * t) / r
                d = u * u + v * v
                if d <= 1 and (best is None or d < best[0]):
                    best = (d, u, v)
            return (best[1], best[2], math.sqrt(1 - best[0])) if best else None
        most = max(p[2] for p in points)
        return (min(p[0] for p in points) - most, min(p[1] for p in points) - most,
                max(p[0] for p in points) + most, max(p[1] for p in points) + most), limb
    points = [pose.world(bone, p) for p in part["points"]]
    bevel = max(0.01, float(part.get("bevel", 2)))

    def poly(x, y):
        inside, near = False, (1e9, 0.0, 0.0)
        for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
            dx, dy = bx - ax, by - ay
            t = min(1.0, max(0.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1)))
            ex, ey = ax + dx * t - x, ay + dy * t - y
            d = math.hypot(ex, ey)
            if d < near[0]:
                near = (d, ex, ey)
        if not inside:
            return None
        lean = max(0.0, 1 - near[0] / bevel) * 0.85
        size = near[0] or 1.0
        return near[1] / size * lean, near[2] / size * lean, math.sqrt(1 - lean * lean)
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)), poly


def shade_level(normal, light, part: dict, x: int, y: int) -> int:
    if part.get("flat"):
        return max(0, min(LEVELS - 1, 3 + int(part.get("shade", 0))))
    lit = normal[0] * light[0] + normal[1] * light[1] + normal[2] * light[2]
    value = 1.6 + lit * 2.1
    if part.get("dither"):
        value += (BAYER[y % 4][x % 4] / 15 - 0.5) * 0.8
    return max(1, min(LEVELS - 1, int(value) + int(part.get("shade", 0))))


def light_of(spec: dict) -> tuple[float, float, float]:
    lx, ly = numbers(spec.get("light", [-1, 1]), "light", 2)
    size = math.sqrt(lx * lx + ly * ly + 1.2)
    return lx / size, ly / size, math.sqrt(1.2) / size


def draw(spec: dict, pose: Pose, clip: str | None) -> list[list]:
    """One frame as rows of (colour name, shade) or None."""
    width, height = spec["size"]
    px, py = spec["pivot"]
    light = light_of(spec)
    cells: list[list] = [[None] * width for _ in range(height)]
    order = sorted(range(len(spec["parts"])), key=lambda i: (spec["parts"][i].get("z", 0), i))
    for i in order:
        part = spec["parts"][i]
        if part.get("only") and clip not in part["only"]:
            continue
        group = part.get("group", f"part{i}")
        if part["shape"] == "pixels":
            if min(pose.scale(part.get("bone"))) < 0.45:
                continue  # a face does not shrink, so it goes when its body flattens
            x0, y0 = pose.world(part.get("bone"), part["at"])
            for dy, row in enumerate(part["rows"]):
                for dx, cell in enumerate(row):
                    x, y = round(px + x0) + dx, round(py - y0) + dy
                    if cell and 0 <= x < width and 0 <= y < height:
                        cells[y][x] = (*pixel_colour(cell, spec, "pixels"), group, True)
            continue
        (left, low, right, high), test = cover(part, pose)
        for y in range(max(0, math.floor(py - high)), min(height, math.ceil(py - low) + 1)):
            for x in range(max(0, math.floor(px + left)), min(width, math.ceil(px + right) + 1)):
                # pixel centres; the pivot pixel's bottom edge is Y 0
                normal = test(x - px, py - y + 0.5)
                if normal:
                    cells[y][x] = (part["colour"], shade_level(normal, light, part, x, y), group,
                                   False)
    return finish(cells, spec)


def finish(cells: list[list], spec: dict) -> list[list]:
    """Drop stray pixels, separate overlapping groups and add the outline."""
    height, width = len(cells), len(cells[0])

    def at(x, y):
        return cells[y][x] if 0 <= x < width and 0 <= y < height else None
    sides = ((1, 0), (-1, 0), (0, 1), (0, -1))
    for y in range(height):
        for x in range(width):
            if cells[y][x] and not cells[y][x][3] and not any(at(x + a, y + b) for a, b in sides):
                cells[y][x] = None
    rank = {}
    for i in sorted(range(len(spec["parts"])), key=lambda i: (spec["parts"][i].get("z", 0), i)):
        rank[spec["parts"][i].get("group", f"part{i}")] = i
    out: list[list] = [[None] * width for _ in range(height)]
    style = spec.get("outline", "colour")
    darkest = min(spec["ramps"], key=lambda n: sum(
        int(spec["ramps"][n][0][i:i + 2], 16) for i in (1, 3, 5)))
    for y in range(height):
        for x in range(width):
            here = cells[y][x]
            if here:
                name, level, group, fixed = here
                if style != "none" and not fixed:
                    # a part behind another one is darker along the edge they share
                    for a, b in sides:
                        other = at(x + a, y + b)
                        if other and not other[3] and other[2] != group \
                                and rank[other[2]] > rank[group]:
                            if style == "ink":
                                name, level = darkest, OUTLINE
                            level = min(level, 1)
                out[y][x] = (name, level)
            elif style != "none":
                near = [at(x + a, y + b) for a, b in sides]
                near = [n for n in near if n]
                if near:
                    out[y][x] = (darkest, OUTLINE) if style in ("dark", "ink") else (
                        max((n[0] for n in near), key=[n[0] for n in near].count), OUTLINE)
    return out


# ---------------------------------------------------------------- building

def poses_of(spec: dict, scale: int = 1, smooth: int = 1) -> tuple[list, dict]:
    """([(frame name, pose, clip name, number)], clip name -> frames, speed and loop)."""
    bones = read_bones(spec)
    rest = {"rot": {}, "move": {}, "scale": {}}
    clips = sprite_clips.clips_for(spec.get("rig", "none"), bones, spec)
    if not clips:
        return [(spec["name"], Pose(bones, rest), None, 0)], {}
    frames, sheet = [], {}
    for name, clip in clips.items():
        rows, count = [], clip["frames"] * smooth
        for i in range(count):
            t = i / count if clip["loop"] else i / max(1, count - 1)
            frame = sprite_clips.pose_at(clip, t)
            if clip.get("ground"):
                settle(spec, bones, frame, clip, t, scale)
            key = f"{spec['name']}_{name}_{i}"
            frames.append((key, Pose(bones, frame), name, i))
            rows.append(key)
        sheet[name] = {"frames": rows, "fps": clip["fps"] * smooth, "loop": clip["loop"]}
    return frames, sheet


def settle(spec: dict, bones: dict, frame: dict, clip: dict, t: float,
           scale: int) -> None:
    """Move the root so the lowest point of the body stands on the ground, on whole pixels."""
    root = next(iter(bones))
    pose = Pose(bones, frame)
    solid = [p for p in spec["parts"] if p["shape"] != "pixels" and p.get("bone")
             and not p.get("only")]
    legs = [p for p in solid if FEET.match(p["bone"])]
    low = min((lowest(p, pose) for p in (legs if legs and clip["ground"] != "all" else solid)),
              default=0)
    x, y = frame["move"].get(root, (0, 0))
    lift = sprite_clips.sample(clip["lift"], t)[0] if "lift" in clip else 0
    frame["move"][root] = (x, round((y - low + lift) * scale) / scale)


def lowest(part: dict, pose: Pose) -> float:
    bone = part.get("bone")
    if part["shape"] == "limb":
        scale = sum(pose.scale(bone)) / 2
        return min(pose.world(bone, p[:2])[1] - p[2] * scale for p in part["path"])
    if part["shape"] == "poly":
        return min(pose.world(bone, p)[1] for p in part["points"])
    angle = math.radians(pose.turn(bone) + part.get("rot", 0))
    sx, sy = pose.scale(bone)
    return pose.world(bone, part["at"])[1] - math.hypot(part["r"][0] * sx * math.sin(angle),
                                                       part["r"][1] * sy * math.cos(angle))


def cut_off(frames: dict, size: list[int]) -> list[str]:
    """Frames whose drawing touches the canvas edge, so part of it may be missing."""
    out = []
    for name, rows in frames.items():
        if any(rows[0]) or any(r[0] or r[-1] for r in rows):
            out.append(name)
    return out


def build(args) -> dict:
    spec = read_spec(Path(args.spec))
    spec["name"] = args.name or spec.get("name") or Path(args.spec).stem.split(".")[0]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", spec["name"]):
        raise InputError("the name uses only letters, digits, _ and -")
    allowed = read_allowed(args.palette)
    style = style_of(args.style or spec.get("style", "pixel"))
    accent = spec.get("accent", [])
    if not isinstance(accent, list) or set(accent) - set(spec["palette"]):
        raise InputError("accent is a list of palette names")
    if style in sprite_styles.SMOOTH:
        return build_smooth(spec, args, allowed, style)
    if args.scale is not None or args.smooth != 1:
        raise InputError("--scale and --smooth are for the smooth styles: "
                         f"{', '.join(sprite_styles.SMOOTH)}")
    poses, clips = poses_of(spec)
    frames = {key: draw(spec, pose, clip) for key, pose, clip, _ in poses}
    colours = {}
    for name, shades in spec["ramps"].items():
        for level, shade in enumerate(shades):
            colours[name, level] = nearest(shade, allowed) if allowed else shade
    if style == "8-bit":  # an outline, the colour and a light: three per palette
        colours = {(n, level): colours[n, (0, 3, 3, 3, 4)[level]] for n, level in colours}
    frames = {n: [[colours[c] if c else None for c in row] for row in rows]
              for n, rows in frames.items()}
    if style != "pixel":
        frames = sprite_styles.console(frames, style)
    used = sorted({c for rows in frames.values() for row in rows for c in row if c})
    keys = {value: KEY_CHARS[i] for i, value in enumerate(used)} if len(used) <= len(KEY_CHARS) \
        else {}
    problems = []
    if len(used) > args.max_colours:
        problems.append(f"{len(used)} colours, over {args.max_colours}: share palette names "
                        "between parts, or pass the bible with --palette")
    warnings = [f"{n} touches the edge of the canvas; make 'size' bigger or move the pivot"
                for n in cut_off(frames, spec["size"])]
    data = {"name": spec["name"], "style": style, "size": spec["size"], "pivot": spec["pivot"],
            "colours": used, "clips": clips, "files": [], "problems": problems,
            "warnings": warnings, "dry_run": args.dry_run}
    if problems:
        return data
    grid = {"palette": {".": None, **{k: v for v, k in keys.items()}},
            "max_colours": args.max_colours,
            "frames": {n: ["".join(keys[c] if c else "." for c in row) for row in rows]
                       for n, rows in frames.items()}}
    pixels = {n: [[pixel_sprite.rgba(c) for c in row] for row in rows]
              for n, rows in frames.items()}
    writes = sheet_files(spec["name"], pixels, clips, spec["pivot"], Path(args.out), args.preview,
                         args.zoom)
    if args.grid:
        grid["sheet"] = {"name": spec["name"],
                         "columns": max([len(c["frames"]) for c in clips.values()] or [1])}
        writes.append((Path(args.grid), json.dumps(grid, indent=1).encode()))
    data["files"] = save(writes, args.dry_run)
    return data


def style_of(name: str) -> str:
    style = sprite_styles.FAMILIES.get(name, name)
    if style not in sprite_styles.STYLES:
        raise InputError(f"style must be one of {', '.join(sprite_styles.STYLES)}")
    return style


def smooth_frame(job: tuple) -> list[list[tuple]]:
    spec, pose, clip, number, style, scale = job
    return sprite_styles.draw_frame(spec, pose, clip, style, scale, number, light_of(spec))


def build_smooth(spec: dict, args, allowed: list[str], style: str) -> dict:
    """The sprite at a multiple of its size, with clean edges and part-transparent pixels."""
    scale = args.scale or 4
    if not 2 <= scale <= 16 or not 1 <= args.smooth <= 4:
        raise InputError("--scale must be 2 to 16 and --smooth 1 to 4")
    if args.grid:
        raise InputError("--grid is for pixel styles")
    if allowed:
        spec["palette"] = {n: nearest(v.lower(), allowed) for n, v in spec["palette"].items()}
    poses, clips = poses_of(spec, scale, args.smooth)
    size, pivot = ([v * scale for v in spec[k]] for k in ("size", "pivot"))
    if size[0] * size[1] * len(poses) > MAX_AREA:
        raise InputError(f"{len(poses)} frames of {size[0]}x{size[1]} are too many pixels; lower "
                         "--scale or --smooth")
    jobs = [(spec, pose, clip, number, style, scale) for _, pose, clip, number in poses]
    if len(jobs) > 4 and (os.cpu_count() or 1) > 1:
        with concurrent.futures.ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
            drawn = list(pool.map(smooth_frame, jobs))
    else:
        drawn = [smooth_frame(job) for job in jobs]
    pixels = {key: rows for (key, *_), rows in zip(poses, drawn)}
    warnings = [f"{n} touches the edge of the canvas; make 'size' bigger or move the pivot"
                for n in cut_off({n: [[p[3] > 40 for p in row] for row in rows]
                                  for n, rows in pixels.items()}, size)]
    writes = sheet_files(spec["name"], pixels, clips, pivot, Path(args.out), args.preview, 1, scale)
    return {"name": spec["name"], "style": style, "size": size, "pivot": pivot,
            "colours": sorted(spec["palette"].values()), "clips": clips,
            "files": save(writes, args.dry_run), "problems": [], "warnings": warnings,
            "dry_run": args.dry_run}


# ---------------------------------------------------------------- command line

def recipes() -> dict[str, str]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")).get("about", "")
            for p in sorted(RECIPES.glob("*.json"))}


def copy_recipe(args) -> dict:
    path = RECIPES / f"{args.recipe}.json"
    if not re.fullmatch(r"[a-z0-9-]+", args.recipe) or not path.is_file():
        raise InputError(f"no recipe {args.recipe!r}; it is one of {', '.join(recipes())}")
    out = Path(args.out)
    if out.exists() and not args.force:
        raise InputError(f"{out} exists; --force overwrites it")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return {"files": [str(out)]}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build", help="write the frames and the sheet of a spec")
    make.add_argument("spec")
    make.add_argument("--out", required=True, help="folder for the PNG files")
    make.add_argument("--name")
    make.add_argument("--palette", help="docs/style-bible.md or '#rrggbb,...': every shade snaps "
                                        "to these colours")
    make.add_argument("--style", help=f"{', '.join(sprite_styles.STYLES)}, or a style family of "
                                      "art-style-profiles (default: the spec's, else pixel)")
    make.add_argument("--scale", type=int, help="smooth styles: output pixels per sprite pixel "
                                                "(default 4)")
    make.add_argument("--smooth", type=int, default=1,
                      help="smooth styles: 2 draws twice the frames at twice the speed")
    make.add_argument("--max-colours", type=int, default=MAX_COLOURS)
    make.add_argument("--grid", help="also write the frames as a pixel_sprite.py spec")
    make.add_argument("--preview", help="also write the sheet enlarged, to look at")
    make.add_argument("--zoom", type=int, default=4)
    make.add_argument("--dry-run", action="store_true")
    copy = sub.add_parser("recipe", help="copy the neutral base of a rig, with no design")
    copy.add_argument("recipe")
    copy.add_argument("--out", required=True)
    copy.add_argument("--force", action="store_true", help="overwrite --out")
    sub.add_parser("list", help="bases, shapes and rigs")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    warnings: list[str] = []
    try:
        if args.command == "list":
            data = {"recipes": recipes(), "shapes": list(SHAPES), "rigs": list(sprite_clips.RIGS),
                    "styles": list(sprite_styles.STYLES)}
            summary = f"{len(data['recipes'])} recipes."
        elif args.command == "recipe":
            data = copy_recipe(args)
            summary = f"Wrote {args.out}; draw the game's own design on it, then build it."
        else:
            if not 1 <= args.zoom <= 16:
                raise InputError("--zoom must be 1 to 16")
            data = build(args)
            warnings = data.pop("warnings")
            summary = (f"{'Would write' if args.dry_run else 'Wrote'} {len(data['files'])} "
                       f"file(s), {len(data['colours'])} colours.") if not data["problems"] \
                else f"Not written: {'; '.join(data['problems'])}"
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        text = str(exc) if isinstance(exc, ValueError) else f"bad spec: {exc!r}"
        print(json.dumps({"ok": False, "summary": text, "data": {}, "warnings": [],
                          "next": None}))
        return 2
    ok = not data.get("problems")
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                      "next": "look at the preview, then sprite_check.py on the frames"
                      if args.command == "build" and ok else None}))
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
