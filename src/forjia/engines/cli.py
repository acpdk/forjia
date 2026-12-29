"""CLI for `forjia engine OP`: the engine contract for the engine in game.yaml."""

from __future__ import annotations

import json

from forjia.cli_common import leaf
from forjia.engines.base import EXTRA_OPERATIONS, OPERATIONS
from forjia.engines.select import BACKENDS, run_operation
from forjia.envelope import BadInput

PARAMS = {
    "name": "project, scene, node or script name",
    "path": "target path (project.create: folder; script.add: res:// or src/scripts/ path)",
    "template": "project template: 2d or 3d (O3DE: template name)",
    "version": "engine version for project.create (three.js: r187; ForjIA Engine: a commit)",
    "file": "asset.import: file to import",
    "dest": "asset.import: destination inside the project",
    "scene": "scene path (res://, Assets/..., map, or three.js scene name)",
    "kind": "scene.create: 3d, 2d or ui",
    "asset": "scene.add: imported asset to instance",
    "primitive": "scene.add: box, sphere, capsule, cylinder, plane, camera or light",
    "parent": "scene.add: parent node path (default: root); three.js script.add: node",
    "code": "script.add: source code",
    "code-file": "script.add: file with the source code",
    "language": "script.add: language (default: the engine's main one)",
    "method": "Unity: static method for -executeMethod",
    "camera": "capture: camera node",
    "resolution": "capture, record, measure: WIDTHxHEIGHT (default 1280x720; measure 1920x1080); "
                  "profile: several with commas",
    "out": "output file or folder (measure: a PNG of the last frame; record: .mp4 or .webm)",
    "inputs": "run, capture, record, measure (ForjIA Engine): file with what the player does",
    "entity": "run (ForjIA Engine): ids of the scene to show at the end, separated by commas",
    "frames": "measure: CSV to write with the time of every frame",
    "save": "measure: file to keep its numbers in",
    "baseline": "measure: a file of --save to compare with",
    "since": "logs: 30m, 2h, 1d",
    "suite": "test: folder, suite or filter",
    "platform": "build: windows, linux, macos, web, android, ...",
    "preset": "build: export preset name (Godot)",
    "configuration": "build: debug, release, shipping, profile",
}


def register(sub) -> None:
    parser = leaf(sub, "engine", "Run an engine-contract operation (see docs/ENGINE-CONTRACT.md).",
                  _handle, dry_run=True)
    parser.add_argument("operation", choices=OPERATIONS + EXTRA_OPERATIONS)
    parser.add_argument("--engine", choices=sorted(BACKENDS), help="default: game.yaml")
    parser.add_argument("--project", help="engine project folder (default: from game.yaml)")
    parser.add_argument("--access", choices=("mcp", "cli", "manual"),
                        help="force an access level (default: game.yaml engine.access)")
    for name, help_text in PARAMS.items():
        parser.add_argument(f"--{name}", help=help_text)
    parser.add_argument("--position", help="scene.add: x,y,z")
    parser.add_argument("--seconds", type=float, help="run, measure, record: seconds")
    parser.add_argument("--fps", type=float, help="record: pictures in a second (default 30)")
    parser.add_argument("--target", type=float, help="measure: frames a second (default 60); "
                        "profile: only this one (default 30, 60 and 120)")
    parser.add_argument("--webgl", action="store_true",
                        help="measure: without WebGPU, as an older browser draws the game")
    parser.add_argument("--actions", help='input.map: JSON {"jump": ["space", "joy:a"]} or file')


def _actions(raw: str | None):
    if not raw:
        return None
    from pathlib import Path

    text = Path(raw).read_text(encoding="utf-8") if Path(raw).is_file() else raw
    try:
        return json.loads(text)
    except ValueError as exc:
        raise BadInput(f"--actions is not valid JSON: {exc}") from exc


def _position(raw: str | None) -> list[float] | None:
    if not raw:
        return None
    try:
        return [float(v) for v in raw.split(",")]
    except ValueError as exc:
        raise BadInput("--position must look like 1,0,2") from exc


def build_params(args) -> dict:
    params = {key.replace("-", "_"): getattr(args, key.replace("-", "_")) for key in PARAMS}
    params.update(position=_position(args.position), seconds=args.seconds,
                  target=args.target, fps=args.fps, webgl=args.webgl,
                  actions=_actions(args.actions), dry_run=args.dry_run)
    return {k: v for k, v in params.items() if v not in (None, False)}


def _handle(args):
    return run_operation(args.operation, build_params(args), args.engine, args.project,
                         args.access)
