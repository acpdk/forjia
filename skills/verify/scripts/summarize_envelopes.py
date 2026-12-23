#!/usr/bin/env python3
"""Combine saved forjia envelopes into one pass/fail verification report.

Each input file holds one forjia JSON envelope (or several, one per line). The report lists
every step with its summary, problems and warnings. With --require-artifacts, every file path
named in an envelope's data (keys such as path, png, log, artifact, out) must exist on disk.

Exit codes: 0 every step passed, 1 a step failed or an artifact is missing, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ARTIFACT_KEYS = ("path", "png", "log", "artifact", "out", "capture", "image", "build")
ENGINE_PREFIXES = ("res://", "user://", "Assets/", "/Game/", "Packages/")


def load_envelopes(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"{path} is empty")
    try:
        data = json.loads(text)
        items = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        items = [json.loads(line) for line in text.splitlines() if line.strip()]
    for item in items:
        if not isinstance(item, dict) or "ok" not in item or "summary" not in item:
            raise ValueError(f"{path} does not hold forjia envelopes")
    return items


def artifact_paths(value, key: str = "") -> list[str]:
    """Strings under artifact-like keys, searched recursively."""
    found: list[str] = []
    if isinstance(value, dict):
        for child_key, child in value.items():
            found += artifact_paths(child, child_key)
    elif isinstance(value, list):
        for child in value:
            found += artifact_paths(child, key)
    elif (isinstance(value, str) and key.lower().endswith(ARTIFACT_KEYS) and value
          and not value.startswith(ENGINE_PREFIXES) and "://" not in value):
        found.append(value)
    return found


def summarize(files: list[Path], require_artifacts: bool) -> dict:
    steps, missing = [], []
    for path in files:
        for envelope in load_envelopes(path):
            data = envelope.get("data") or {}
            step = {"file": str(path), "ok": bool(envelope["ok"]),
                    "summary": envelope["summary"],
                    "problems": list(data.get("problems") or []),
                    "warnings": list(envelope.get("warnings") or [])}
            if require_artifacts and envelope["ok"]:
                gone = [p for p in artifact_paths(data) if not Path(p).exists()]
                step["missing_artifacts"] = gone
                missing += gone
            steps.append(step)
    passed = all(s["ok"] for s in steps) and not missing
    return {"ok": passed, "steps": steps, "missing_artifacts": missing,
            "failed": [s["file"] for s in steps if not s["ok"]],
            "warnings": sum(len(s["warnings"]) for s in steps)}


def render_text(report: dict) -> str:
    lines = []
    for step in report["steps"]:
        mark = "PASS" if step["ok"] and not step.get("missing_artifacts") else "FAIL"
        lines.append(f"[{mark}] {step['file']}: {step['summary']}")
        lines += [f"    problem: {p}" for p in step["problems"]]
        lines += [f"    warning: {w}" for w in step["warnings"]]
        lines += [f"    missing artifact: {m}" for m in step.get("missing_artifacts", [])]
    verdict = "All steps passed." if report["ok"] else "Verification failed."
    lines.append(f"{verdict} {len(report['steps'])} step(s), {report['warnings']} warning(s).")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help="files holding forjia envelopes")
    parser.add_argument("--require-artifacts", action="store_true",
                        help="fail when a file path named in an envelope does not exist")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)
    files = [Path(f) for f in args.files]
    try:
        absent = [str(f) for f in files if not f.is_file()]
        if absent:
            raise ValueError(f"not found: {', '.join(absent)}")
        report = summarize(files, args.require_artifacts)
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print(json.dumps({"ok": False, "error": str(error)}) if args.json else f"error: {error}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else render_text(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
