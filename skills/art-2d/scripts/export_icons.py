#!/usr/bin/env python3
"""Export SVG icons to PNG at several sizes with the Inkscape 1.x command line.

Usage:
  python export_icons.py SVG_OR_DIR [...] --sizes 32,64,128 --out DIR [--id ID] [--dry-run]

For each SVG and size runs
  inkscape IN.svg --export-type=png --export-filename OUT/<name>_<size>.png -w SIZE -h SIZE
(with --export-id ID --export-id-only when --id is given). Square sizes keep icons crisp on a
pixel grid; author SVGs on a square page. Then checks that every PNG exists with the requested
size. Prints one JSON object. Exit codes: 0 ok, 1 an export failed or has the wrong size,
2 bad input, 3 Inkscape not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TIMEOUT_S = 120


def png_size(path: Path) -> tuple[int, int] | None:
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def collect(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        files += sorted(path.glob("*.svg")) if path.is_dir() else [path]
    return files


def command(inkscape: str, svg: Path, out: Path, size: int, element: str | None) -> list[str]:
    args = [inkscape, str(svg), "--export-type=png", f"--export-filename={out}",
            "-w", str(size), "-h", str(size)]
    if element:
        args += [f"--export-id={element}", "--export-id-only"]
    return args


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inputs", nargs="+", help="SVG files or folders of SVGs")
    parser.add_argument("--sizes", default="32,64,128", help="comma-separated pixel sizes")
    parser.add_argument("--out", required=True)
    parser.add_argument("--id", help="export only this SVG element id")
    parser.add_argument("--inkscape", help="path to inkscape (default: from PATH)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    svgs = collect(args.inputs)
    bad = [str(s) for s in svgs if s.suffix.lower() != ".svg" or not s.is_file()]
    try:
        sizes = [int(s) for s in args.sizes.split(",") if s.strip()]
    except ValueError:
        sizes = []
    if bad or not svgs or not sizes or min(sizes) <= 0:
        print(json.dumps({"ok": False, "summary": "Give existing SVG files and positive sizes.",
                          "data": {"bad": bad}, "warnings": [], "next": None}))
        return 2
    inkscape = args.inkscape or shutil.which("inkscape") or ("inkscape" if args.dry_run else None)
    if inkscape is None:
        print(json.dumps({"ok": False, "summary": "Inkscape was not found.",
                          "data": {"missing_tool": "inkscape",
                                   "install": "https://inkscape.org/release/"},
                          "warnings": [], "next": None}))
        return 3
    out = Path(args.out)
    plan = [(svg, size, out / f"{svg.stem}_{size}.png") for svg in svgs for size in sizes]
    commands = [command(inkscape, svg, target, size, args.id) for svg, size, target in plan]
    if args.dry_run:
        print(json.dumps({"ok": True, "summary": f"Would export {len(plan)} PNG(s).",
                          "data": {"commands": commands}, "warnings": [], "next": None}))
        return 0
    out.mkdir(parents=True, exist_ok=True)
    problems = []
    for (_svg, size, target), cmd in zip(plan, commands):
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S)
        actual = png_size(target) if target.is_file() else None
        if result.returncode != 0 or actual != (size, size):
            problems.append(f"{target.name}: expected {size}x{size}, got {actual} "
                            f"(exit {result.returncode}) {result.stderr.strip()[-200:]}")
    ok = not problems
    print(json.dumps({"ok": ok, "summary": f"Exported {len(plan) - len(problems)}/{len(plan)} "
                                          "icon PNG(s).",
                      "data": {"out": str(out), "problems": problems,
                               "files": [str(t) for _, _, t in plan]},
                      "warnings": [], "next": f"forjia asset check {out}" if ok else None},
                     indent=2))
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
