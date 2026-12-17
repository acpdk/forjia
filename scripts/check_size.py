"""Fail when a code file grows past the size cap (docs/FOUNDATIONS.md, "Code size").

Files already over the cap are listed in scripts/size-baseline.json with their current size;
they may only shrink, and the baseline must be lowered when they do (a ratchet). Counts every
line, blank lines included.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_LINES = 1500
CODE_SUFFIXES = {".py", ".gd", ".sh", ".ps1", ".mjs", ".js", ".cs", ".go", ".luau", ".lua"}
BASELINE = ROOT / "scripts" / "size-baseline.json"


def tracked_code_files() -> list[Path]:
    listed = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                            check=True).stdout.splitlines()
    return [ROOT / name for name in listed if Path(name).suffix in CODE_SUFFIXES]


def line_count(path: Path) -> int:
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def problems(files: list[Path], baseline: dict[str, int]) -> list[str]:
    found = []
    for path in files:
        if not path.is_file():
            continue
        name = path.relative_to(ROOT).as_posix()
        lines = line_count(path)
        limit = baseline.get(name, MAX_LINES)
        if lines > limit:
            kind = "baseline" if name in baseline else "cap"
            found.append(f"{name}: {lines} lines, over its {kind} of {limit}")
        elif name in baseline and lines < limit:
            found.append(f"{name}: shrank to {lines} lines; set it to {lines} in "
                         f"size-baseline.json (or remove it if under {MAX_LINES})")
    return found


def main() -> int:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.is_file() else {}
    found = problems(tracked_code_files(), baseline)
    for line in found:
        print(line)
    print(f"file size: {len(found)} problem(s), cap {MAX_LINES} lines")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
