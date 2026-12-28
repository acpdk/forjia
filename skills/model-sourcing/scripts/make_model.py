#!/usr/bin/env python3
"""Build a stylised low-poly game model as a .glb with nothing installed (standard library only).

The last rung of the model chain before a placeholder: when no CC0 model fits and Blender is not
available, this still gives a real model instead of an engine capsule or cube. Characters come
rigged and animated; props are shaped from a profile, never a plain cylinder, sphere or box.

  python make_model.py humanoid --out characters/player/player.glb --name Player \
      --bible docs/style-bible.md --height 1.6 --head 1.3 --top hood --seed 7
  python make_model.py quadruped --out characters/fox/fox.glb --name Fox --height 0.6
  python make_model.py lantern --out props/lantern/lantern.glb --height 0.5
  python make_model.py --list

Kinds: humanoid and quadruped (skinned, clips idle, walk, run, jump, attack, hit
and death), and the props barrel, lantern, bottle, mushroom, tree and rock. For anything else
(weapons, vehicles, buildings, other creatures) use model_kit.py.
Colours: --palette "#rrggbb,..." or the `## Palette` section of --bible, in the order
main, accent, skin, dark, hair; missing ones are derived.
Shape: --height in metres, --build (0.7 slim to 1.4 heavy), --head (head size, 1 = realistic
eighth of the height, 1.5 = cartoon), --top (none, hair, hood, hat, ears) and --seed for small
differences between characters of one cast.

The file is glTF 2.0: one mesh, one material with an embedded palette texture (nearest filter,
so each part keeps a flat palette colour), flat-shaded triangles, Y up, front +Z, metres, the
origin at the feet. Prints one JSON object with --json. --dry-run writes nothing.
Exit codes: 0 written, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import traceback
from pathlib import Path

import model_clips
from model_bodies import CHARACTERS, TOPS, humanoid, prop, quadruped
from model_gltf import build_gltf
from model_math import InputError
from model_palette import ROLES, read_palette

PROPS = ("barrel", "lantern", "bottle", "mushroom", "tree", "rock")
KINDS = CHARACTERS + PROPS


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("kind", nargs="?", choices=KINDS)
    p.add_argument("--out", help=".glb file to write")
    p.add_argument("--name", help="object name (default: the file name)")
    p.add_argument("--height", type=float, help="metres (default by kind)")
    p.add_argument("--build", type=float, default=1.0, help="0.7 slim to 1.4 heavy")
    p.add_argument("--head", type=float, default=1.4, help="head size: 1 realistic, 1.5 cartoon")
    p.add_argument("--top", choices=TOPS, default="hair")
    p.add_argument("--palette", help="#rrggbb list: main, accent, skin, dark, hair, light")
    p.add_argument("--bible", help="style bible whose '## Palette' gives the colours")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--list", action="store_true", help="list the kinds and options")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--json", action="store_true")
    return p


DEFAULT_HEIGHT = {"humanoid": 1.7, "quadruped": 0.8, "barrel": 0.9, "bottle": 0.3,
                  "lantern": 0.45, "mushroom": 0.4, "tree": 4.0, "rock": 1.0}


def make(args) -> dict:
    if not args.kind or not args.out:
        raise InputError("give a kind and --out (or --list)")
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    if not 0.5 <= args.build <= 1.6 or not 0.8 <= args.head <= 2.5:
        raise InputError("--build must be 0.5-1.6 and --head 0.8-2.5")
    args.height = args.height or DEFAULT_HEIGHT[args.kind]
    if not 0.05 <= args.height <= 50:
        raise InputError("--height must be 0.05-50 metres")
    name = args.name or re.sub(r"[^A-Za-z0-9_]", "_", Path(args.out).stem) or "Model"
    colours = read_palette(args.palette, args.bible)
    rng = random.Random(args.seed)
    rig, anims = None, None
    if args.kind == "humanoid":
        mesh, rig = humanoid(args, colours, rng)
    elif args.kind == "quadruped":
        mesh, rig = quadruped(args, colours, rng)
    else:
        mesh = prop(args.kind, args, colours, rng)
    if rig:
        kind = "biped" if args.kind == "humanoid" else "quadruped"
        anims = model_clips.bake(model_clips.presets(kind, rig), rig, mesh, args.height)
    data = build_gltf(name, mesh, rig, colours, anims)
    if not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "kind": args.kind, "name": name, "triangles": len(mesh.tris),
            "joints": len(rig.names) if rig else 0, "animations": sorted(anims or {}),
            "height_m": args.height, "palette": colours, "bytes": len(data),
            "written": not args.dry_run}


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.list:
        data = {"characters": list(CHARACTERS), "props": list(PROPS), "tops": list(TOPS),
                "palette_roles": list(ROLES), "default_height_m": DEFAULT_HEIGHT}
        print(json.dumps({"ok": True, "data": data}, indent=2) if args.json else
              "\n".join(f"{k}: {v}" for k, v in data.items()))
        return 0
    try:
        data = make(args)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    summary = (f"{'Would write' if args.dry_run else 'Wrote'} {data['out']}: {data['kind']}, "
               f"{data['triangles']} triangles, {data['joints']} joints, "
               f"clips {', '.join(data['animations']) or 'none'}.")
    print(json.dumps({"ok": True, "summary": summary, "data": data}, indent=2) if args.json
          else summary)
    return 0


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
