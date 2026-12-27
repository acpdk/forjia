#!/usr/bin/env python3
"""Compose a whole pixel-art scene in parallax layers from a JSON file.

  python pixel_scene.py list                                   the depth plan and what can be drawn
  python pixel_scene.py recipe layers --out art-source/level1.scene.json
  python pixel_scene.py build art-source/level1.scene.json --out art/scenes/level1 \
      --preview level1.png --zoom 4

A scene has colour ramps, a sun and layers from back to front. A layer lists what it draws: sky,
sun, stars, clouds, mountains, hills, forest, sea, mist, walls, ground, grass, trees, lamps, light,
leaves, sprites of sprite_kit.py, and shapes of the game's own. build writes one transparent PNG
per layer (LAYER.png), scene.json with each layer's scroll factor for the engine, and the
composed --preview. The format is in references/pixel-scenes.md.

Prints one JSON object. --dry-run writes nothing. Exit codes: 0 ok, 1 a check failed (nothing
written), 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

import scene_back
import scene_front
from pixel_canvas import Canvas, write
from sprite_sheet import HEX, InputError

SCENES = Path(__file__).resolve().parents[1] / "assets" / "scenes"
KINDS = {**scene_back.KINDS, **scene_front.KINDS}
MAX_SIDE = 1024
MAX_COLOURS = 64
NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")


class Scene:
    """What the drawing functions share."""

    def __init__(self, spec: dict, folder: Path) -> None:
        self.sun, self.seed, self.folder = spec.get("sun", [0, 0]), spec.get("seed", 1), folder


def read_scene(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the scene {path}: {exc}") from exc
    if not isinstance(spec, dict) or not isinstance(spec.get("layers"), list) or not spec["layers"]:
        raise InputError("a scene is an object with a list of 'layers'")
    size = spec.get("size", [384, 216])
    if len(size) != 2 or not all(isinstance(s, int) and 16 <= s <= MAX_SIDE for s in size):
        raise InputError(f"size must be two whole numbers from 16 to {MAX_SIDE}")
    spec["size"] = size
    ramps = {n: v.split() if isinstance(v, str) else v for n, v in spec.get("ramps", {}).items()}
    for name, shades in ramps.items():
        if len(shades) < 1 or not all(HEX.fullmatch(str(s)) for s in shades):
            raise InputError(f"ramp {name} must list #rrggbb colours, dark to light")
    if "ink" not in ramps:
        raise InputError("ramps needs 'ink', the outline colour")
    spec["ramps"] = ramps
    names = [str(layer.get("name")) for layer in spec["layers"]]
    if len(set(names)) != len(names) or not all(NAME.fullmatch(n) for n in names):
        raise InputError("every layer needs its own name of a-z, 0-9, - and _")
    return spec


def draw_layer(layer: dict, scene: Scene, blank: Canvas) -> Canvas:
    canvas = blank.new()
    for i, item in enumerate(layer.get("draw", [])):
        args = {k: v for k, v in item.items() if k not in ("kind", "note")}
        kind = item.get("kind")
        label = f"layer {layer['name']}, item {i} ({kind})"
        if kind not in KINDS:
            raise InputError(f"{label}: kind must be one of {', '.join(KINDS)}")
        try:
            KINDS[kind](canvas, scene, **args)
        except (TypeError, KeyError, IndexError, ValueError) as exc:
            raise InputError(f"{label}: {exc}") from exc
    return canvas


def build(args) -> dict:
    path = Path(args.spec)
    spec = read_scene(path)
    blank = Canvas(*spec["size"], dict(spec["ramps"]))
    scene, whole, out = Scene(spec, path.parent), blank.new(), Path(args.out)
    writes, layers = [], []
    for layer in spec["layers"]:
        canvas = draw_layer(layer, scene, blank)
        whole.blit(canvas)
        writes.append((out / f"{layer['name']}.png", canvas.png()))
        layers.append({"image": f"{layer['name']}.png", "scroll": layer.get("scroll", 1.0)})
    colours = sorted(whole.colours())
    data = {"size": spec["size"], "colours": len(colours), "layers": layers, "problems": []}
    if len(colours) > args.max_colours:
        data["problems"].append(f"{len(colours)} colours, over {args.max_colours}: share ramps "
                                "between layers")
        return {**data, "files": []}
    writes.append((out / "scene.json", json.dumps(
        {"size": spec["size"], "layers": layers, "palette": colours}, indent=1).encode()))
    if args.preview:
        writes.append((Path(args.preview), whole.png(args.zoom)))
    if not args.dry_run:
        for target, content in writes:
            write(target, content)
    return {**data, "files": [str(p) for p, _ in writes]}


def recipes() -> dict[str, str]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")).get("about", "")
            for p in sorted(SCENES.glob("*.json"))}


def copy_recipe(args) -> dict:
    if args.recipe not in recipes():
        raise InputError(f"no scene {args.recipe!r}; it is one of {', '.join(recipes())}")
    out = Path(args.out)
    if out.exists() and not args.force:
        raise InputError(f"{out} exists; --force overwrites it")
    if not args.dry_run:
        write(out, (SCENES / f"{args.recipe}.json").read_bytes())
    return {"files": [str(out)]}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build", help="draw the layers of a scene")
    make.add_argument("spec")
    make.add_argument("--out", required=True, help="folder for the layers")
    make.add_argument("--preview", help="also write the composed scene, enlarged by --zoom")
    make.add_argument("--zoom", type=int, default=4)
    make.add_argument("--max-colours", type=int, default=MAX_COLOURS)
    make.add_argument("--dry-run", action="store_true")
    copy = sub.add_parser("recipe", help="copy the grey depth plan: layers, no place")
    copy.add_argument("recipe")
    copy.add_argument("--out", required=True)
    copy.add_argument("--force", action="store_true", help="overwrite --out")
    copy.add_argument("--dry-run", action="store_true")
    sub.add_parser("list", help="the depth plan, and every kind with what it does")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "list":
            data = {"scenes": recipes(),
                    "kinds": {n: (f.__doc__ or n).strip().split("\n")[0] for n, f in KINDS.items()}}
            summary = f"{len(data['scenes'])} scenes, {len(KINDS)} kinds."
        elif args.command == "recipe":
            data = copy_recipe(args)
            summary = f"{'Would write' if args.dry_run else 'Wrote'} {args.out}; draw " \
                      "the game's own place on it, then build it."
        else:
            if not 1 <= args.zoom <= 16:
                raise InputError("--zoom must be 1 to 16")
            data = build(args)
            summary = f"Not written: {'; '.join(data['problems'])}" if data["problems"] else (
                f"{'Would write' if args.dry_run else 'Wrote'} {len(data['files'])} file(s), "
                f"{data['colours']} colours.")
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        text = str(exc) if isinstance(exc, ValueError) else f"bad scene: {exc!r}"
        print(json.dumps({"ok": False, "summary": text, "data": {}, "warnings": [],
                          "next": None}))
        return 2
    ok = not data.get("problems")
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                      "next": "look at the preview at full size, name its weakest part, fix it, "
                              "and build again" if args.command == "build" and ok else None}))
    return 0 if ok else 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
