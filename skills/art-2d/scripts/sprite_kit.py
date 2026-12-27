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
import json
import os
import re
import sys
import traceback
from pathlib import Path

import pixel_sprite
import sprite_clips
import sprite_styles
import style_console
from sprite_draw import draw, light_of
from sprite_poses import poses_of
from sprite_sheet import InputError, nearest, read_allowed, save, sheet_files
from sprite_spec import SHAPES, read_spec

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes"
MAX_AREA = 60_000_000  # pixels of all frames of a smooth sprite
MAX_COLOURS = 32      # common practice for a cohesive sprite
KEY_CHARS = ("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
             "!$%&()*+,-/:;<=>?@[]^_{|}~")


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
        frames = style_console.console(frames, style)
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
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
