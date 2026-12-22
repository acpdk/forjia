"""Run the same checks as CI locally: `uv run python scripts/ci.py fast|full`.

fast: lint, file sizes, guarantees, skills, catalog, plugin agents and the test suite. No network.
full: fast, plus the dependency audit (needs network). The ci-full workflow also runs the tests
on Linux, macOS and Windows and with Godot; locally, engine tests run when GODOT_BIN and
FORJIA_GODOT point to a Godot binary.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

FAST = [
    ("lint", ["ruff", "check", "."]),
    ("file size", [PY, "scripts/check_size.py"]),
    ("guarantees", [PY, "scripts/check_guarantees.py"]),
    ("skills", ["forjia", "skills", "validate", "--strict"]),
    ("catalog", [PY, "scripts/check_catalog.py"]),
    ("agents", [PY, "scripts/sync_agents.py", "--check"]),
    ("tests", [PY, "-m", "pytest", "-q"]),
]


def audit_steps(requirements: Path) -> list[tuple[str, list[str]]]:
    return [
        ("export lockfile", ["uv", "export", "--format", "requirements-txt", "--all-extras",
                             "--no-emit-project", "--quiet", "--output-file", str(requirements)]),
        ("dependency audit", ["pip-audit", "--requirement", str(requirements), "--disable-pip",
                              "--require-hashes", "--progress-spinner", "off",
                              # no fixed Pillow yet; ImageMath is never used (debt D44)
                              "--ignore-vuln", "CVE-2026-137940"]),
    ]


def run(steps: list[tuple[str, list[str]]]) -> int:
    for name, command in steps:
        start = time.monotonic()
        print(f"== {name}: {' '.join(command)}", flush=True)
        try:
            code = subprocess.run(command, cwd=ROOT, check=False).returncode
        except FileNotFoundError:
            print(f"== {name}: '{command[0]}' not found; run `uv sync --all-extras` first",
                  flush=True)
            return 2
        print(f"== {name}: {'ok' if code == 0 else f'FAILED (exit {code})'} "
              f"in {time.monotonic() - start:.1f}s", flush=True)
        if code != 0:
            return code
    return 0


def main(argv: list[str]) -> int:
    level = argv[0] if argv else "fast"
    if level == "fast":
        return run(FAST)
    if level == "full":
        with tempfile.TemporaryDirectory() as folder:
            return run(FAST + audit_steps(Path(folder) / "requirements.txt"))
    print("usage: ci.py fast|full", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
