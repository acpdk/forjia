#!/usr/bin/env python3
"""Find the first tick where two simulation checksum logs diverge, or scan code for hazards.

    desync_check.py run-a.csv run-b.csv [--json]
    desync_check.py --scan SRC_DIR [--json]

Logs are CSV with the columns `tick,checksum` and optionally `system` (one row per system per
tick). Two runs of the same input log must produce identical rows. The comparison reports the
first tick whose checksums differ, the systems that differ there, and ticks present in only
one log. Exit 1 on any divergence.

`--scan` walks .cs, .gd, .cpp, .h, .hpp, .rs, .ts, .js, .lua and .py files and reports calls that
commonly break determinism: wall-clock time, global or unseeded random, frame delta, unordered
iteration and fast-math pragmas. Hazards in rendering or UI code are expected; they matter only
inside the deterministic core. Scan findings are warnings unless `--strict` is given.
Exit codes: 0 pass, 1 divergence (or hazards with --strict), 2 bad input. Python 3.10+,
standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SUFFIXES = {".cs", ".gd", ".cpp", ".cc", ".h", ".hpp", ".rs", ".ts", ".js", ".lua", ".py"}
HAZARDS = [
    ("wall-clock time", re.compile(r"\b(DateTime\.Now|Time\.time\b|Time\.realtimeSinceStartup|"
                                   r"Time\.get_ticks|OS\.get_ticks|Date\.now|performance\.now|"
                                   r"SystemTime::now|Instant::now|os\.time|time\.time\(|"
                                   r"std::chrono::system_clock|FPlatformTime::Seconds)")),
    ("global random", re.compile(r"\b(Random\.Range|Random\.value|UnityEngine\.Random|"
                                 r"Math\.random|randf\(|randi\(|randf_range|randi_range|"
                                 r"FMath::Rand|std::rand\b|\brand\(\)|thread_rng|"
                                 r"math\.random|random\.random\()")),
    ("frame delta", re.compile(r"\b(Time\.deltaTime|GetDeltaSeconds|DeltaSeconds|"
                               r"get_process_delta_time|delta_secs\(\))")),
    ("unordered iteration", re.compile(r"\b(foreach\s*\(\s*var\s+\w+\s+in\s+\w*(Dict|Set|Map)\w*|"
                                       r"HashMap|HashSet|std::unordered_map|"
                                       r"std::unordered_set|TMap|TSet)\b")),
    ("fast math", re.compile(r"(-ffast-math|/fp:fast|fp:fast|#pragma\s+float_control)")),
]
MAX_FILE_BYTES = 2_000_000


class InputError(Exception):
    pass


def load_log(path: Path) -> dict[tuple[str, str], str]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    rows: dict[tuple[str, str], str] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not {"tick", "checksum"} <= set(reader.fieldnames or []):
            raise InputError(f"{path.name} needs the columns tick, checksum")
        for row in reader:
            try:
                tick = int(row["tick"])
            except ValueError as exc:
                raise InputError(f"{path.name}: tick {row['tick']!r} is not a whole number") \
                    from exc
            rows[(f"{tick:012d}", (row.get("system") or "all").strip())] = \
                row["checksum"].strip().lower()
    if not rows:
        raise InputError(f"{path.name} has no rows")
    return rows


def compare(a: dict, b: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    shared = sorted(set(a) & set(b))
    first = next((key for key in shared if a[key] != b[key]), None)
    data: dict = {"rows_compared": len(shared), "first_divergent_tick": None, "systems": []}
    if first is not None:
        tick = first[0]
        systems = sorted(k[1] for k in shared if k[0] == tick and a[k] != b[k])
        data["first_divergent_tick"] = int(tick)
        data["systems"] = systems
        problems.append(f"logs diverge at tick {int(tick)} in {', '.join(systems)}")
    only = len(set(a) ^ set(b))
    if only:
        warnings.append(f"{only} row(s) are in only one log (different run lengths?)")
    return data, problems, warnings


def scan(root: Path) -> tuple[dict, list[str]]:
    if not root.is_dir():
        raise InputError(f"Folder not found: {root}")
    findings = []
    for path in sorted(root.rglob("*")):
        if path.suffix not in SUFFIXES or not path.is_file():
            continue
        if path.stat().st_size > MAX_FILE_BYTES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            for label, pattern in HAZARDS:
                if pattern.search(line):
                    findings.append({"file": path.relative_to(root).as_posix(),
                                     "line": number, "hazard": label})
    lines = [f"{f['file']}:{f['line']}: {f['hazard']}" for f in findings]
    return {"hazards": findings}, lines


def emit(args, ok, code, summary, data, problems, warnings) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare checksum logs or scan for hazards.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("logs", nargs="*", help="two checksum CSV logs")
    parser.add_argument("--scan", help="source folder to scan for determinism hazards")
    parser.add_argument("--strict", action="store_true", help="hazards fail the scan")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.scan:
            data, lines = scan(Path(args.scan))
            problems, warnings = (lines, []) if args.strict else ([], lines)
            ok = not problems
            summary = f"{len(lines)} determinism hazard(s) found."
        else:
            if len(args.logs) != 2:
                raise InputError("give two logs, or --scan FOLDER")
            data, problems, warnings = compare(load_log(Path(args.logs[0])),
                                               load_log(Path(args.logs[1])))
            ok = not problems
            summary = ("Logs match on every shared tick." if ok
                       else f"Desync at tick {data['first_divergent_tick']}.")
    except (InputError, OSError, csv.Error) as exc:
        return emit(args, False, 2, str(exc), {}, [], [])
    return emit(args, ok, 0 if ok else 1, summary, data, problems, warnings)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
