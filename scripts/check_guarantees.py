"""Fail when docs/guarantees.md has a guarantee without proof.

Every `## G<n>` section needs at least one `- Test: path::name` line. Each named test file must
exist and define that function. `- Planned:` and `- Not tested:` lines must name a debt row
(`D<n>`) that exists in docs/debt.md.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECTION_RE = re.compile(r"^## (G\d+)\b", re.M)
TEST_RE = re.compile(r"^- Test: (\S+?)::(\w+)\s*$")
GAP_RE = re.compile(r"^- (?:Planned|Not tested): .*\((D\d+)\)\s*$")
DEBT_RE = re.compile(r"^\| (D\d+) \|", re.M)


def sections(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    parts = SECTION_RE.split(text)
    for name, body in zip(parts[1::2], parts[2::2]):
        found[name] = [line.strip() for line in body.splitlines() if line.startswith("- ")]
    return found


def check_line(line: str, root: Path, debt_ids: set[str]) -> str | None:
    test = TEST_RE.match(line)
    if test:
        path, name = root / test[1], test[2]
        if not path.is_file():
            return f"test file not found: {test[1]}"
        if not re.search(rf"^def {name}\(", path.read_text(encoding="utf-8"), re.M):
            return f"{test[1]} has no test named {name}"
        return None
    gap = GAP_RE.match(line)
    if gap:
        return None if gap[1] in debt_ids else f"debt row {gap[1]} is not in docs/debt.md"
    return f"line is not '- Test:', '- Planned:' or '- Not tested:' with a debt id: {line}"


def problems(root: Path) -> list[str]:
    text = (root / "docs" / "guarantees.md").read_text(encoding="utf-8")
    debt_ids = set(DEBT_RE.findall((root / "docs" / "debt.md").read_text(encoding="utf-8")))
    found = []
    guarantees = sections(text)
    if not guarantees:
        found.append("docs/guarantees.md has no '## G<n>' sections")
    for name, lines in guarantees.items():
        if not any(TEST_RE.match(line) for line in lines):
            found.append(f"{name}: no '- Test:' line")
        found += [f"{name}: {issue}" for line in lines
                  if (issue := check_line(line, root, debt_ids))]
    return found


def main() -> int:
    found = problems(ROOT)
    for line in found:
        print(line)
    print(f"guarantees: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
