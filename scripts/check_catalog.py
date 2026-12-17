"""Fail when catalog.yaml lists a skill that does not exist, misses one, or has layer unknown."""

from __future__ import annotations

import sys
from pathlib import Path

from forjia.skills.catalog import UNKNOWN_LAYER, build, catalog_path, read_entries

ROOT = Path(__file__).resolve().parents[1]


def problems(skills_root: Path) -> list[str]:
    existing = read_entries(catalog_path(skills_root))
    entries, added, removed = build(skills_root, existing)
    found = [f"{name}: missing from catalog.yaml (run `forjia skills catalog`)" for name in added]
    found += [f"{name}: in catalog.yaml but has no skill folder" for name in removed]
    found += [f"{name}: layer is {UNKNOWN_LAYER}" for name, fields in entries.items()
              if fields.get("layer") == UNKNOWN_LAYER and name not in added]
    return found


def main() -> int:
    found = problems(ROOT / "skills")
    for line in found:
        print(line)
    print(f"catalog: {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
