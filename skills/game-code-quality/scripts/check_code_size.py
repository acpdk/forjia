#!/usr/bin/env python3
"""Check game code for size limits, silenced errors and per-frame hot-path smells.

Scans GDScript, JavaScript, TypeScript, C#, C++ and Python files. Reports:
  problems: files over --max-file lines (default 500) and functions over --max-function lines
            (default 120), and errors caught and dropped with no comment that says why, unless
            the baseline lists the file and it has not grown;
  warnings: files over 300 lines, functions over 40 lines, and lookups or allocations inside
            per-frame functions (_process, _physics_process, Update, FixedUpdate, LateUpdate, Tick;
            in JavaScript update, animate, render, tick, loop and requestAnimationFrame callbacks).
Folders of other people's or generated code (node_modules, addons, dist, build, any folder that
starts with a dot...) and .min.js and .d.ts files are skipped.
The baseline (--baseline FILE, JSON {path: lines}) is a ratchet: listed files may only shrink.
--write-baseline records every file that fails now.

Exit codes: 0 no problems (warnings fail only with --strict), 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import traceback
from pathlib import Path

from js_functions import FRAME_CALLBACKS, blank_text, functions_js
from silent_errors import silent_in_braces, silent_in_python

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXTENSIONS = {".gd": "indent", ".py": "indent", ".cs": "brace", ".cpp": "brace", ".h": "brace",
              ".hpp": "brace", ".cc": "brace",
              **dict.fromkeys((".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".mts", ".cts"), "js")}
GENERATED = (".min.js", ".min.mjs", ".d.ts", ".d.mts", ".d.cts")
SKIP_DIRS = {"addons", "Library", "Intermediate", "Binaries", "DerivedDataCache", "ThirdParty",
             "node_modules", "Plugins", "Packages", "Temp", "obj", "bin", "dist", "build",
             "builds", "vendor", "coverage", "venv", "site-packages"}  # and dot folders
SOFT_FILE, SOFT_FUNCTION = 300, 40
INDENT_DEF_RE = re.compile(r"^(\s*)(?:static\s+)?(?:func|def)\s+(\w+)")
BRACE_DEF_RE = re.compile(
    r"^\s*(?:[\w<>\[\],*&~:]+\s+)+(?:\w+::)*(~?\w+)\s*\([^;{}]*\)\s*(?:const\s*)?"
    r"(?:override\s*)?(?:final\s*)?\{?\s*$")
CONTROL = {"if", "for", "foreach", "while", "switch", "catch", "return", "else", "using", "lock",
           "new", "sizeof", "delete"}
HOT_FUNCTIONS = {"_process", "_physics_process", "Update", "FixedUpdate", "LateUpdate", "Tick"}
JS_HOT_FUNCTIONS = {"update", "animate", "render", "tick", "loop", "onBeforeRender",
                    *(f"{name} callback" for name in FRAME_CALLBACKS)}
GD_SMELLS = [
    (re.compile(r"\bget_node\(|\$[\w\"/]|\bfind_child\(|\bget_nodes_in_group\("),
     "node lookup every frame; cache it in _ready"),
    (re.compile(r"\b(pre)?load\("), "resource load every frame; load once"),
]
CS_SMELLS = [
    (re.compile(r"\bGetComponents?\s*<|\bFindObjects?OfType|\bGameObject\.Find|\bFind\w*ByType"),
     "component or object search every frame; cache the reference"),
    (re.compile(r"\bnew\s+(List|Dictionary|HashSet)\s*<|\bnew\s+\w+\[\d*\]"),
     "allocation every frame; reuse a buffer"),
    (re.compile(r"\$\""), "string building every frame; update text only on change"),
]
CPP_SMELLS = [
    (re.compile(r"\bGetAllActorsOfClass\b|\bFindComponentByClass\b|\bNewObject\s*<"),
     "actor search or object creation every tick; cache or use events"),
]
JS_SMELLS = [
    (re.compile(r"(?<!throw )\bnew\s+[A-Z][\w.]*|\.clone\(\)"),
     "object created every frame; create it once and reuse it (set, copy)"),
    (re.compile(r"\.getObjectByName\(|\.traverse\(|\bquerySelector|\bgetElementById\("),
     "scene or page search every frame; cache the reference"),
    (re.compile(r"\.load(Async)?\("), "resource load every frame; load once"),
]
HOT_SMELLS = {".gd": GD_SMELLS, ".cs": CS_SMELLS, ".cpp": CPP_SMELLS, ".cc": CPP_SMELLS,
              ".h": CPP_SMELLS, ".hpp": CPP_SMELLS,
              **{suffix: JS_SMELLS for suffix, kind in EXTENSIONS.items() if kind == "js"}}


def functions_indent(lines: list[str]) -> list[tuple[str, int, int]]:
    found = []
    for start, line in enumerate(lines):
        match = INDENT_DEF_RE.match(line)
        if not match:
            continue
        depth, end = len(match.group(1).expandtabs(4)), start
        for index in range(start + 1, len(lines)):
            text = lines[index]
            if text.strip() and len(text) - len(text.lstrip()) <= depth and \
                    not text.strip().startswith("#"):
                break
            if text.strip():
                end = index
        found.append((match.group(2), start, end))
    return found


def functions_brace(lines: list[str]) -> list[tuple[str, int, int]]:
    found = []
    for start, line in enumerate(lines):
        match = BRACE_DEF_RE.match(line)
        if not match or match.group(1) in CONTROL:
            continue
        depth, opened = 0, False
        for index in range(start, min(len(lines), start + 2000)):
            depth += lines[index].count("{") - lines[index].count("}")
            opened = opened or "{" in lines[index]
            if not opened and index > start + 1:
                break
            if opened and depth <= 0:
                found.append((match.group(1), start, index))
                break
    return found


def hot_path_warnings(suffix: str, name: str, body: list[str], first_line: int) -> list[str]:
    comment = "#" if suffix in {".gd", ".py"} else "//"
    warnings = []
    for offset, text in enumerate(body, first_line):
        code = text.split(comment, 1)[0]
        warnings += [f"line {offset} in {name}: {why}"
                     for pattern, why in HOT_SMELLS.get(suffix, []) if pattern.search(code)]
    return warnings


def find_functions(kind: str, text: str) -> tuple[list[tuple[str, int, int, int]], list[str]]:
    """(name, first line, last line, length) of each function, and the lines to search for
    smells."""
    if kind == "js":
        return functions_js(text)
    lines = text.splitlines()
    finder = functions_indent if kind == "indent" else functions_brace
    return [(name, start, end, end - start + 1) for name, start, end in finder(lines)], lines


def silent_errors(suffix: str, text: str, code: list[str]) -> list[str]:
    if suffix == ".py":
        return silent_in_python(text)
    if EXTENSIONS[suffix] == "indent":  # GDScript has no exceptions
        return []
    return silent_in_braces("\n".join(code) if EXTENSIONS[suffix] == "js" else blank_text(text),
                            text)


def check_file(path: Path, max_function: int) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    kind, total = EXTENSIONS[path.suffix], len(text.splitlines())
    functions, code = find_functions(kind, text)
    hot = JS_HOT_FUNCTIONS if kind == "js" else HOT_FUNCTIONS
    result = {"lines": total, "problems": silent_errors(path.suffix, text, code), "warnings": []}
    for name, start, end, length in functions:
        where = f"{name} (line {start + 1}, {length} lines)"
        if length > max_function:
            result["problems"].append(f"function {where} exceeds {max_function}")
        elif length > SOFT_FUNCTION:
            result["warnings"].append(f"function {where} is over {SOFT_FUNCTION}; split it")
        if name in hot:
            result["warnings"] += hot_path_warnings(path.suffix, name, code[start + 1:end + 1],
                                                    start + 2)
    if total > SOFT_FILE:
        result["warnings"].append(f"{total} lines (over {SOFT_FILE}); split by responsibility")
    return result


def is_source(name: str) -> bool:
    return Path(name).suffix in EXTENSIONS and not name.endswith(GENERATED)


def source_files(roots: list[Path]) -> list[Path]:
    files = set()
    for root in roots:
        if root.is_file():
            files |= {root} if is_source(root.name) else set()
            continue
        for folder, subfolders, names in os.walk(root):
            subfolders[:] = [d for d in subfolders if d not in SKIP_DIRS and d[0] != "."]
            files |= {Path(folder) / name for name in names if is_source(name)}
    return sorted(files)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="source files or folders")
    parser.add_argument("--max-file", type=int, default=500)
    parser.add_argument("--max-function", type=int, default=120)
    parser.add_argument("--baseline", help="JSON ratchet of old files allowed to fail")
    parser.add_argument("--write-baseline", action="store_true",
                        help="write the files that fail now to --baseline and exit")
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser.parse_args(argv)


def load_baseline(args) -> dict:
    if args.write_baseline and not args.baseline:
        raise ValueError("--write-baseline needs --baseline FILE")
    path = Path(args.baseline) if args.baseline else None
    if not path or args.write_baseline or not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def apply_limits(report: dict, baseline: dict, max_file: int) -> None:
    for path, result in report.items():
        lines, allowed = result["lines"], baseline.get(path)
        if allowed is None:
            if lines > max_file:
                result["problems"].append(f"{lines} lines exceed the limit {max_file}")
        elif lines > allowed:  # a small file may grow: its own problems are no longer excused
            if lines > max_file:
                result["problems"].append(f"{lines} lines exceed the baseline {allowed}")
        else:  # an old file that has not grown: its long functions are known
            result["warnings"] = result["problems"] + result["warnings"]
            result["problems"] = []


def print_report(report: dict, failing: dict, as_json: bool) -> None:
    if as_json:
        flagged = {p: r for p, r in report.items() if r["problems"] or r["warnings"]}
        problems = [f"{path}: {p}" for path, row in failing.items() for p in row["problems"]]
        print(json.dumps({"ok": not failing, "files": len(report), "problems": problems,
                          "report": flagged}, indent=2))
        return
    for path, result in report.items():
        for line in result["problems"]:
            print(f"{path}: problem: {line}")
        for line in result["warnings"]:
            print(f"{path}: warning: {line}")
    print(f"{len(report)} file(s) checked, {len(failing)} failing.")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    roots = [Path(p) for p in args.paths]
    try:
        if any(not r.exists() for r in roots):
            raise ValueError("a path does not exist")
        baseline = load_baseline(args)
        report = {f.as_posix(): check_file(f, args.max_function) for f in source_files(roots)}
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    apply_limits(report, baseline, args.max_file)
    if args.write_baseline:
        over = {p: r["lines"] for p, r in report.items() if r["problems"]}
        Path(args.baseline).write_text(json.dumps(over, indent=2, sort_keys=True) + "\n")
        print(f"Wrote {len(over)} file(s) to {args.baseline}.")
        return 0
    failing = {p: r for p, r in report.items() if r["problems"] or (args.strict and r["warnings"])}
    print_report(report, failing, args.json)
    return 1 if failing else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
