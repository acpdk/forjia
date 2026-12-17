#!/usr/bin/env python3
"""Export Tiled maps or tilesets from the command line, headless on Linux through Xvfb.

Usage:
  python tiled_export.py MAP.tmx [MAP2.tmx ...] --out DIR [--format tscn|json|lua|...]
                         [--tileset] [--embed-tilesets] [--dry-run]

Runs `tiled --export-map [format] <source> <target>` (or --export-tileset) for each file. The
target extension follows the format: tscn (Godot 4 scene), json/tmj, lua, csv, ... When no
--format is given, Tiled picks the format from the target extension (default .tmj).
On Linux without a DISPLAY it wraps the call in `xvfb-run -a`, because Tiled needs an X server
even for exports. Checks that each target file was written and is not empty.
Prints one JSON object. Exit codes: 0 ok, 1 an export failed, 2 bad input, 3 Tiled (or
xvfb-run when needed) not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXTENSIONS = {"tscn": ".tscn", "json": ".tmj", "tmj": ".tmj", "lua": ".lua", "csv": ".csv",
              "tmx": ".tmx", "tsx": ".tsx", "gmx": ".gmx", "yy": ".yy"}
TIMEOUT_S = 300


def emit(ok: bool, summary: str, data: dict, code: int) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                      "next": data.pop("next", None)}, indent=2))
    return code


def needs_xvfb() -> bool:
    return sys.platform.startswith("linux") and not os.environ.get("DISPLAY") \
        and not os.environ.get("WAYLAND_DISPLAY")


def build(tiled: str, source: Path, target: Path, fmt: str | None, tileset: bool,
          embed: bool, wrapper: list[str]) -> list[str]:
    flag = "--export-tileset" if tileset else "--export-map"
    args = [*wrapper, tiled, flag]
    if fmt:
        args.append(fmt)
    if embed and not tileset:
        args.append("--embed-tilesets")
    return [*args, str(source), str(target)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sources", nargs="+", help=".tmx maps (or .tsx with --tileset)")
    parser.add_argument("--out", required=True, help="output folder")
    parser.add_argument("--format", help="Tiled export format short name, e.g. tscn, json, lua")
    parser.add_argument("--tileset", action="store_true", help="export tilesets, not maps")
    parser.add_argument("--embed-tilesets", action="store_true")
    parser.add_argument("--tiled", help="path to tiled (default: from PATH)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    sources = [Path(s) for s in args.sources]
    missing = [str(s) for s in sources if not s.is_file()]
    if missing:
        return emit(False, f"Not found: {missing}", {}, 2)
    tiled = args.tiled or shutil.which("tiled") or ("tiled" if args.dry_run else None)
    if tiled is None:
        return emit(False, "Tiled was not found.", {"missing_tool": "tiled",
                                                     "install": "https://www.mapeditor.org/"}, 3)
    wrapper: list[str] = []
    if needs_xvfb():
        xvfb = shutil.which("xvfb-run") or ("xvfb-run" if args.dry_run else None)
        if xvfb is None:
            return emit(False, "No display and xvfb-run is missing.",
                        {"missing_tool": "xvfb-run",
                         "install": "Debian/Ubuntu: sudo apt install xvfb"}, 3)
        wrapper = [xvfb, "-a"]
    ext = EXTENSIONS.get((args.format or "").lower(), ".tmj" if not args.tileset else ".tsj")
    out = Path(args.out)
    plan = [(s, out / f"{s.stem}{ext}") for s in sources]
    commands = [build(tiled, s, t, args.format, args.tileset, args.embed_tilesets, wrapper)
                for s, t in plan]
    if args.dry_run:
        return emit(True, f"Would export {len(plan)} file(s).", {"commands": commands}, 0)
    out.mkdir(parents=True, exist_ok=True)
    failures = []
    for (source, target), command in zip(plan, commands):
        result = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_S)
        if result.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
            failures.append({"source": str(source), "exit": result.returncode,
                             "stderr": (result.stderr or result.stdout).strip()[-300:]})
    data = {"out": str(out), "files": [str(t) for _, t in plan], "failures": failures}
    if failures:
        return emit(False, f"{len(failures)} of {len(plan)} export(s) failed.", data, 1)
    data["next"] = "forjia engine asset.import --file " + str(plan[0][1])
    return emit(True, f"Exported {len(plan)} file(s) to {out}.", data, 0)


if __name__ == "__main__":
    sys.exit(main())
