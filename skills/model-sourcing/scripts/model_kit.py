#!/usr/bin/env python3
"""Build almost any object, creature or vehicle as a .glb from a JSON list of parts.

  python model_kit.py list                                 neutral bases, shapes and rigs
  python model_kit.py recipe many-legs --out art-source/<id>/<id>.json
  python model_kit.py build art-source/spider/spider.json --out creatures/spider/spider.glb \
      --bible docs/style-bible.md --height 0.8
  python model_kit.py joints art-source/knight/knight.json  joint names and positions
  python model_preview.py creatures/spider/spider.glb --out spider.png --clips

Start from the base of the rig, build the game's own design in place of its grey masses, build,
look at the preview, repeat. The spec format (shapes, colours, joints, clips) is in
references/model-kit-spec.md. The .glb is glTF 2.0 like make_model.py's: one mesh, Y up, front
+Z, metres, origin at the feet, clips by rig. The stylised finish (default) has one material with
a palette texture; --finish realistic rounds the shapes and gives each surface (skin, cloth, bark,
steel...) a PBR material with relief, and shades the creases.

build reports triangles, joints and clips, and fails on a part that floats in the air away from
the rest (mark a deliberate one "floats": true) or a model over --max-triangles.
Prints one JSON object with --json. --dry-run writes nothing. Exit codes: 0 written, 1 a check
failed (nothing written), 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import traceback
from pathlib import Path

import model_clips
import model_real
from kit_parts import SHAPES, Assembly, Colours
from kit_rig import custom_clips, floating_parts, make_rig
from kit_spec import FINISHES, RECIPES, TEXTURES, finish_of, read_spec, recipe_path
from model_gltf import build_gltf
from model_math import InputError, add, mul
from model_palette import ROLES, read_palette


def assemble(spec: dict, args, folder: Path | None = None) -> dict:
    """Everything build_gltf needs, plus the report."""
    named = read_palette(args.palette, args.bible)
    given = bool(args.palette or args.bible)
    for name, value in spec.get("palette", {}).items():
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
            raise InputError(f"palette {name}: {value!r} is not #rrggbb")
        if not given or name not in ROLES:
            named[name] = value.lower()
    colours = Colours(named)
    real = finish_of(spec, args) == "realistic"
    if real:
        colours.materials = model_real.Materials(dict(spec.get("materials", {})), folder,
                                                 args.texture, 1)
    rig, body, kind, _ = make_rig(spec, args)
    made = Assembly(colours, rig)
    made.shading = spec.get("shading", "flat")
    if made.shading not in ("flat", "smooth"):
        raise InputError("shading must be flat or smooth")
    made.own_finish = spec.get("finish") == "realistic"
    if body:
        made.add_body(body)
        points = [p for tri in body.tris for p in tri[:3]]
        made.solids.append({"label": "base", "floats": False,
                            "low": tuple(map(min, zip(*points))),
                            "high": tuple(map(max, zip(*points)))})
    for i, part in enumerate(spec.get("parts", [])):
        label = f"part {i}" + (f" ({part['note']})" if part.get("note") else "")
        made.add_part(part, label, colours, near=folder)
    points = [p for tri in made.mesh.tris for p in tri[:3]]
    low, high = [tuple(f(p[a] for p in points) for a in range(3)) for f in (min, max)]
    height = args.height or spec.get("height")
    scale = float(height) / (high[1] - low[1]) if height else 1.0
    floor = (0, -low[1], 0)

    def fit(p):
        return mul(add(p, floor), scale)
    made.mesh.tris = [(fit(t[0]), fit(t[1]), fit(t[2]), *t[3:]) for t in made.mesh.tris]
    rig.world = [fit(p) for p in rig.world]
    size = [round((h - lo) * scale, 3) for lo, h in zip(low, high)]
    clips = {}
    if kind != "none" or spec.get("clips"):
        clips = {**model_clips.presets(kind, rig), **custom_clips(spec.get("clips", {}))}
    problems = [f"{label} floats away from the rest; move it until it touches, or mark it "
                "\"floats\": true" for label in floating_parts(made.solids,
                                                               math.dist(low, high))]
    limit = args.max_triangles or FINISHES[finish_of(spec, args)]
    if len(made.mesh.tris) > limit:
        problems.append(f"{len(made.mesh.tris)} triangles, over {limit}; lower "
                        "'detail' and 'sides'")
    warnings = []
    if given:
        known = {named[r] for r in ROLES}
        extra = sorted(k for k in spec.get("palette", {}) if k not in ROLES
                       and named[k] not in known)
        if extra:
            warnings.append(f"colours outside the bible palette: {', '.join(extra)}")
    return {"mesh": made.mesh, "rig": rig if clips else None, "clips": clips, "size": size,
            "colours": colours, "scale": scale, "problems": problems, "warnings": warnings}


def build(args) -> dict:
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    path = Path(args.spec)
    spec = read_spec(path)
    if args.height is not None and not 0.02 <= args.height <= 200:
        raise InputError("--height must be 0.02-200 metres")
    made = assemble(spec, args, path.parent)
    name = args.name or spec.get("name") or re.sub(r"[^A-Za-z0-9_]", "_", Path(args.out).stem)
    colours, rig = made["colours"], made["rig"]
    skip = {k for k, v in spec.get("clips", {}).items() if v is None}
    wanted = {k: v for k, v in made["clips"].items() if k not in skip}
    baked = model_clips.bake(wanted, rig, made["mesh"], made["size"][1]) if wanted else {}
    if colours.materials:
        data = model_real.build_gltf(name, made["mesh"], rig, colours.surfaces, baked,
                                     colours.materials, made["scale"])
    else:
        data = build_gltf(name, made["mesh"], rig, colours.cells, baked,
                          frozenset(colours.glow))
    written = not made["problems"] and not args.dry_run
    if written:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "name": name, "triangles": len(made["mesh"].tris),
            "joints": len(rig.names) if rig else 0, "size_m": made["size"],
            "animations": sorted(baked),
            "loops": sorted(n for n, c in wanted.items() if c.get("loop")),
            "finish": finish_of(spec, args),
            "materials": sorted({v[0].rstrip("|") for v in colours.surfaces.values()}),
            "colours": len(colours.cells), "glows": bool(colours.glow), "bytes": len(data),
            "problems": made["problems"], "warnings": made["warnings"], "written": written}


def recipes() -> dict[str, str]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")).get("about", "")
            for p in sorted(RECIPES.glob("*.json"))}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub_ = p.add_subparsers(dest="command", required=True)
    one = sub_.add_parser("build", help="write the .glb of a spec")
    one.add_argument("spec")
    one.add_argument("--out", required=True)
    one.add_argument("--name")
    one.add_argument("--height", type=float, help="metres; the whole model is scaled to it")
    one.add_argument("--max-triangles", type=int,
                     help=f"default {', '.join(f'{v} {k}' for k, v in FINISHES.items())}")
    one.add_argument("--texture", type=int, choices=TEXTURES, default=512,
                     help="pixels of a realistic surface's tile (default 512)")
    one.add_argument("--dry-run", action="store_true")
    joints = sub_.add_parser("joints", help="joint names and positions of a spec")
    joints.add_argument("spec")
    for cmd in (one, joints):
        cmd.add_argument("--finish", choices=sorted(FINISHES),
                         help="stylised (flat palette colours) or realistic (PBR materials)")
        cmd.add_argument("--palette", help='"#rrggbb,..." in the order ' + ", ".join(ROLES))
        cmd.add_argument("--bible", help="docs/style-bible.md, for its ## Palette")
    copy = sub_.add_parser("recipe", help="copy the neutral base of a rig, with no design")
    copy.add_argument("recipe")
    copy.add_argument("--out", help="where to write it (default: print it)")
    copy.add_argument("--force", action="store_true", help="overwrite --out")
    for cmd in (one, joints, copy, sub_.add_parser("list", help="bases, shapes and rigs")):
        cmd.add_argument("--json", action="store_true")
    return p


def run(args) -> tuple[int, str, dict]:
    if args.command == "list":
        found = recipes()
        text = "\n".join(f"{k}: {v}" for k, v in found.items())
        return 0, f"{text}\nshapes: {', '.join(SHAPES)}\nrigs: {', '.join(model_clips.RIGS)}", \
            {"recipes": found, "shapes": list(SHAPES), "rigs": list(model_clips.RIGS)}
    if args.command == "recipe":
        text = recipe_path(args.recipe).read_text(encoding="utf-8")
        if not args.out:
            return 0, text, {"spec": json.loads(text)}
        out = Path(args.out)
        if out.exists() and not args.force:
            raise InputError(f"{out} exists; --force overwrites it")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return 0, f"Wrote {out}; change it to the game's design, then build it.", {"out": args.out}
    if args.command == "joints":
        rig = make_rig(read_spec(Path(args.spec)), args)[0]
        data = {n: [round(c, 3) for c in p] for n, p in zip(rig.names, rig.world)}
        return 0, "\n".join(f"{n}: {p}" for n, p in data.items()), {"joints": data}
    data = build(args)
    if data["problems"]:
        return 1, "Not written: " + "; ".join(data["problems"]), data
    return 0, (f"{'Wrote' if data['written'] else 'Would write'} {data['out']}: "
               f"{data['triangles']} triangles, {data['joints']} joints, "
               f"{'x'.join(map(str, data['size_m']))} m, clips "
               f"{', '.join(data['animations']) or 'none'}. Look at it with model_preview.py."
               + "".join(f"\n  warning: {w}" for w in data["warnings"])), data


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        code, summary, data = run(args)
    except (InputError, TypeError, KeyError, AttributeError) as exc:
        message = str(exc) if isinstance(exc, InputError) else f"bad spec: {exc!r}"
        print(json.dumps({"ok": False, "summary": message}) if args.json else f"error: {message}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    print(json.dumps({"ok": code == 0, "summary": summary, "data": data}, indent=2) if args.json
          else summary)
    return code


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
