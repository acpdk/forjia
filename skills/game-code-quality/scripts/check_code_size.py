#!/usr/bin/env python3
"""Check game code for size limits and per-frame hot-path smells.

Scans GDScript, C#, C++ and Python files. Reports:
  problems: files over --max-file lines (default 1500) unless listed in the baseline and not
            grown; functions over --max-function lines (default 120);
  warnings: files over 300 lines, functions over 40 lines, and lookups or allocations inside
            per-frame functions (_process, _physics_process, Update, FixedUpdate, LateUpdate, Tick).
The baseline (--baseline FILE, JSON {path: lines}) is a ratchet: listed files may only shrink.
--write-baseline records every file currently over --max-file.

Exit codes: 0 no problems (warnings fail only with --strict), 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXTENSIONS = {".gd": "indent", ".py": "indent", ".cs": "brace", ".cpp": "brace", ".h": "brace",
              ".hpp": "brace", ".cc": "brace"}
SKIP_DIRS = {"addons", "Library", "Intermediate", "Binaries", "DerivedDataCache", "ThirdParty",
             ".godot", ".git", "node_modules", "Plugins", "Packages", "Temp", "obj", "bin"}
SOFT_FILE, SOFT_FUNCTION = 300, 40
INDENT_DEF_RE = re.compile(r"^(\s*)(?:static\s+)?(?:func|def)\s+(\w+)")
BRACE_DEF_RE = re.compile(
    r"^\s*(?:[\w<>\[\],*&~:]+\s+)+(?:\w+::)*(~?\w+)\s*\([^;{}]*\)\s*(?:const\s*)?"
    r"(?:override\s*)?(?:final\s*)?\{?\s*$")
CONTROL = {"if", "for", "foreach", "while", "switch", "catch", "return", "else", "using", "lock",
           "new", "sizeof", "delete"}
HOT_FUNCTIONS = {"_process", "_physics_process", "Update", "FixedUpdate", "LateUpdate", "Tick"}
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
HOT_SMELLS = {".gd": GD_SMELLS, ".cs": CS_SMELLS, ".cpp": CPP_SMELLS, ".cc": CPP_SMELLS,
              ".h": CPP_SMELLS, ".hpp": CPP_SMELLS}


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


def check_file(path: Path, max_function: int) -> dict:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    finder = functions_indent if EXTENSIONS[path.suffix] == "indent" else functions_brace
    result = {"lines": len(lines), "problems": [], "warnings": []}
    for name, start, end in finder(lines):
        length = end - start + 1
        where = f"{name} (line {start + 1}, {length} lines)"
        if length > max_function:
            result["problems"].append(f"function {where} exceeds {max_function}")
        elif length > SOFT_FUNCTION:
            result["warnings"].append(f"function {where} is over {SOFT_FUNCTION}; split it")
        if name in HOT_FUNCTIONS:
            result["warnings"] += hot_path_warnings(path.suffix, name, lines[start + 1:end + 1],
                                                    start + 2)
    if len(lines) > SOFT_FILE:
        result["warnings"].append(f"{len(lines)} lines (over {SOFT_FILE}); split by responsibility")
    return result


def source_files(roots: list[Path]) -> list[Path]:
    files = []
    for root in roots:
        candidates = [root] if root.is_file() else root.rglob("*")
        for path in candidates:
            rel = path.relative_to(root).parts if root.is_dir() else ()
            if path.is_file() and path.suffix in EXTENSIONS and not SKIP_DIRS & set(rel[:-1]):
                files.append(path)
    return sorted(files)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="source files or folders")
    parser.add_argument("--max-file", type=int, default=1500)
    parser.add_argument("--max-function", type=int, default=120)
    parser.add_argument("--baseline", help="JSON ratchet of files allowed over --max-file")
    parser.add_argument("--write-baseline", action="store_true",
                        help="write files currently over --max-file to --baseline and exit")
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


def apply_ratchet(report: dict, baseline: dict, max_file: int) -> None:
    for path, result in report.items():
        allowed = baseline.get(path)
        if result["lines"] > max_file and (allowed is None or result["lines"] > allowed):
            limit = f"baseline {allowed}" if allowed is not None else f"limit {max_file}"
            result["problems"].append(f"{result['lines']} lines exceed the {limit}")


def print_report(report: dict, failing: dict, as_json: bool) -> None:
    if as_json:
        flagged = {p: r for p, r in report.items() if r["problems"] or r["warnings"]}
        print(json.dumps({"ok": not failing, "files": len(report), "report": flagged}, indent=2))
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
        report = {str(f): check_file(f, args.max_function) for f in source_files(roots)}
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.write_baseline:
        over = {p: r["lines"] for p, r in report.items() if r["lines"] > args.max_file}
        Path(args.baseline).write_text(json.dumps(over, indent=2, sort_keys=True) + "\n")
        print(f"Wrote {len(over)} file(s) to {args.baseline}.")
        return 0
    apply_ratchet(report, baseline, args.max_file)
    failing = {p: r for p, r in report.items() if r["problems"] or (args.strict and r["warnings"])}
    print_report(report, failing, args.json)
    return 1 if failing else 0

if __name__ == "__main__":
    sys.exit(main())
