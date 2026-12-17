"""Run the CI locally, exactly as GitHub runs it: `uv run python scripts/ci.py fast|full`.

fast: lint, file sizes, guarantees, skills, catalog and the test suite. No network.
full: fast, plus the dependency audit (needs network). Engine tests run when an engine binary
is found (GODOT_BIN / FORJIA_GODOT), as they do in the ci-full workflow.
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
    ("tests", [PY, "-m", "pytest", "-q"]),
]


def audit_steps(requirements: Path) -> list[tuple[str, list[str]]]:
    return [
        ("export lockfile", ["uv", "export", "--format", "requirements-txt", "--all-extras",
                             "--no-emit-project", "--quiet", "--output-file", str(requirements)]),
        ("dependency audit", ["pip-audit", "--requirement", str(requirements), "--disable-pip",
                              "--require-hashes", "--progress-spinner", "off"]),
    ]


def run(steps: list[tuple[str, list[str]]]) -> int:
    for name, command in steps:
        start = time.monotonic()
        print(f"== {name}: {' '.join(command)}", flush=True)
        code = subprocess.run(command, cwd=ROOT, check=False).returncode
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
