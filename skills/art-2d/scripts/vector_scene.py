#!/usr/bin/env python3
"""Compose a whole vector scene in parallax layers from a JSON file, as SVG and PNG.

  python vector_scene.py list                                  the depth plan and what can be drawn
  python vector_scene.py recipe layers --out art-source/level1.vector.json
  python vector_scene.py build art-source/level1.vector.json --out art/scenes/level1 \
      --preview level1.png

A scene has a colour table, a light (sun) and layers from back to front: sky, glow, cloud, ridge,
trunks, foliage, grass, fern, mushroom, shafts, haze, motes, and `art`, the game's own drawings as
SVG shapes. build writes one SVG per layer, scene.svg with all of them and scene.json with each
layer's scroll factor. --png also writes each layer as a transparent PNG, and --preview the
composed scene; both need Chrome, Chromium or Edge (or its path in FORJIA_BROWSER), and --scale 2
doubles their size. The format is in references/vector-scenes.md.

Prints one JSON object. --dry-run writes nothing. Exit codes: 0 ok, 1 no browser to make the PNG
files or it failed (the SVG files are written), 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import inspect
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import vector_shapes
from sprite_sheet import InputError
from vector_shapes import COLOUR, KINDS, Scene

SCENES = Path(__file__).resolve().parents[1] / "assets" / "vector-scenes"
NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")
MAX_SIDE = 4096
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
            "msedge", "microsoft-edge")
PLACES = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
          "C:/Program Files/Google/Chrome/Application/chrome.exe",
          "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
TIMEOUT = 90


def read_scene(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the scene {path}: {exc}") from exc
    if not isinstance(spec, dict) or not isinstance(spec.get("layers"), list) or not spec["layers"]:
        raise InputError("a scene is an object with a list of 'layers'")
    size = spec.setdefault("size", [1920, 1080])
    if len(size) != 2 or not all(isinstance(s, int) and 16 <= s <= MAX_SIDE for s in size):
        raise InputError(f"size must be two whole numbers from 16 to {MAX_SIDE}")
    colours = spec.setdefault("colours", {})
    if not all(COLOUR.fullmatch(str(v)) for v in colours.values()):
        raise InputError("colours must map names to #rrggbb")
    names = [str(layer.get("name")) for layer in spec["layers"]]
    if len(set(names)) != len(names) or not all(NAME.fullmatch(n) for n in names):
        raise InputError("every layer needs its own name of a-z, 0-9, - and _")
    return spec


def paint(value, colours: dict, curves: dict):
    """Colour names ($name) and curve names (@name) replaced by what they stand for."""
    if isinstance(value, list):
        return [paint(v, colours, curves) for v in value]
    if not isinstance(value, str):
        return value
    if value.startswith("@"):
        if value[1:] not in curves:
            raise InputError(f"no curve {value!r}; there are {', '.join(curves) or 'none'}")
        return curves[value[1:]]

    def colour(match):
        if match[1] not in colours:
            raise InputError(f"no colour ${match[1]}; there are {', '.join(colours)}")
        return colours[match[1]]
    return re.sub(r"\$([a-z][a-z0-9_-]*)", colour, value)


def draw_layer(layer: dict, scene: Scene, spec: dict) -> str:
    out = []
    for i, item in enumerate(layer.get("draw", [])):
        kind, label = item.get("kind"), f"layer {layer['name']}, item {i} ({item.get('kind')})"
        if kind not in KINDS:
            raise InputError(f"{label}: kind must be one of {', '.join(KINDS)}")
        args = {k: paint(v, spec["colours"], spec.get("curves", {})) for k, v in item.items()
                if k not in ("kind", "note")}
        try:
            out.append(KINDS[kind](scene, **args))
        except (TypeError, KeyError, IndexError, ValueError, ZeroDivisionError) as exc:
            raise InputError(f"{label}: {exc}") from exc
    return "\n".join(out)


def document(scene: Scene, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{scene.width}" '
            f'height="{scene.height}" viewBox="0 0 {scene.width} {scene.height}">\n'
            f'<defs>{"".join(scene.defs)}</defs>\n{body}\n</svg>\n')


def browser() -> str | None:
    chosen = os.environ.get("FORJIA_BROWSER")
    if chosen:
        return chosen
    return next((p for p in map(shutil.which, BROWSERS) if p), None) \
        or next((p for p in PLACES if Path(p).is_file()), None)


def rasterise(program: str, svg: Path, png: Path, size: list[int], scale: int) -> str | None:
    """Writes the PNG with a headless browser; returns what went wrong, or None."""
    width, height = size
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "page.html"
        page.write_text("<!doctype html><style>html,body{margin:0;overflow:hidden}"
                        f"svg{{display:block}}</style>{svg.read_text(encoding='utf-8')}",
                        encoding="utf-8")
        png.parent.mkdir(parents=True, exist_ok=True)
        command = [program, "--headless", "--disable-gpu", "--hide-scrollbars",
                   "--default-background-color=00000000", f"--force-device-scale-factor={scale}",
                   f"--user-data-dir={folder}/profile", f"--window-size={width},{height}",
                   f"--screenshot={png.resolve()}", page.as_uri()]
        if getattr(os, "geteuid", lambda: 1)() == 0:  # Chrome refuses its sandbox to root
            command.insert(1, "--no-sandbox")
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT,
                                 check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return f"the browser did not make {png.name}: {exc}"
    if not png.is_file():
        return f"the browser did not make {png.name}: {run.stderr.strip()[-300:]}"
    got = struct.unpack(">II", png.read_bytes()[16:24])
    if got != (width * scale, height * scale):
        return f"{png.name} is {got[0]}x{got[1]}, not {width * scale}x{height * scale}"
    return None


def build(args) -> dict:
    spec, out = read_scene(Path(args.spec)), Path(args.out)
    writes, layers, groups, whole = [], [], [], Scene(spec)
    for layer in spec["layers"]:
        alone = Scene(spec)
        writes.append((out / f"{layer['name']}.svg",
                       document(alone, draw_layer(layer, alone, spec))))
        groups.append(f'<g id="{layer["name"]}">{draw_layer(layer, whole, spec)}</g>')
        layers.append({"image": f"{layer['name']}.{'png' if args.png else 'svg'}",
                       "scroll": layer.get("scroll", 1.0)})
    writes.append((out / "scene.svg", document(whole, "\n".join(groups))))
    writes.append((out / "scene.json", json.dumps(
        {"size": spec["size"], "scale": args.scale if args.png else 1, "layers": layers},
        indent=1)))
    pictures = [(p, p.with_suffix(".png")) for p, _ in writes[:len(layers)]] if args.png else []
    if args.preview:
        pictures.append((out / "scene.svg", Path(args.preview)))
    data = {"size": spec["size"], "layers": layers, "problems": [],
            "files": [str(p) for p, _ in writes] + [str(p) for _, p in pictures]}
    if args.dry_run:
        return data
    out.mkdir(parents=True, exist_ok=True)
    for target, text in writes:
        target.write_text(text, encoding="utf-8")
    program = browser() if pictures else None
    if pictures and not program:
        data["problems"].append("no Chrome, Chromium or Edge found for the PNG files; install one "
                                "or set FORJIA_BROWSER to its path")
    for svg, png in pictures if program else ():
        problem = rasterise(program, svg, png, spec["size"], args.scale)
        data["problems"] += [problem] if problem else []
    return data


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
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes((SCENES / f"{args.recipe}.json").read_bytes())
    return {"files": [str(out)]}


def usage(function) -> str:
    keys = [n if p.default is p.empty else f"{n}={p.default!r}"
            for n, p in inspect.signature(function).parameters.items() if p.kind == p.KEYWORD_ONLY]
    return ", ".join(keys)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub = p.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build", help="draw the layers of a scene")
    make.add_argument("spec")
    make.add_argument("--out", required=True, help="folder for the layers")
    make.add_argument("--png", action="store_true", help="also write each layer as a PNG")
    make.add_argument("--preview", help="also write the composed scene as this PNG")
    make.add_argument("--scale", type=int, default=1, choices=(1, 2, 3))
    make.add_argument("--dry-run", action="store_true")
    copy = sub.add_parser("recipe", help="copy the grey depth plan: layers, no place")
    copy.add_argument("recipe")
    copy.add_argument("--out", required=True)
    copy.add_argument("--force", action="store_true", help="overwrite --out")
    copy.add_argument("--dry-run", action="store_true")
    sub.add_parser("list", help="the depth plan, and every kind with its keys")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "list":
            data = {"scenes": recipes(), "kinds": {n: usage(f) for n, f in KINDS.items()}}
            summary = f"{len(data['scenes'])} scenes, {len(vector_shapes.KINDS)} kinds."
        elif args.command == "recipe":
            data = copy_recipe(args)
            summary = f"{'Would write' if args.dry_run else 'Wrote'} {args.out}; draw " \
                      "the game's own place on it, then build it."
        else:
            data = build(args)
            summary = "; ".join(data["problems"]) or \
                f"{'Would write' if args.dry_run else 'Wrote'} {len(data['files'])} file(s)."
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
